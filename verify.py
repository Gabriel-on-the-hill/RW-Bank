"""
Verify integrity of the R&W question banks — the four core banks and the four
extension banks that append to them.

Checks every question for:
  1. Answer letter is A, B, C, or D.
  2. Exactly 4 options, labeled A./B./C./D. in order.
  3. The explanation text agrees with the `answer` field
     (looks for "Choice X is the best answer" / "Choice X is correct").
  4. No duplicate IDs — within a file or anywhere across all eight.
  5. Required fields present and non-empty.
  6. Every referenced `image` file actually exists in assets/.
  7. Merge provenance, PSAT mapping derivation, and trust status are valid.
  8. Retired alias IDs are unique and do not collide with canonical IDs.

The extension banks are parsed too, and they need a different parser: each one
ends with `questionBank_X.push(...questionBank_X_EXT);` after the array literal,
which the original "everything after the = is JSON" approach choked on.

Extension questions carry classifier-assigned difficulty (`difficultyStatus:
"provisional"`). That is not an error and is not reported as one — the page
labels them so a tutor can see which difficulties are a guess.
"""

import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = [
    ('CON', 'data-conventions.js',             'questionBank_CON',     False),
    ('CS',  'data-craft-structure.js',         'questionBank_CS',      False),
    ('EOI', 'data-expression-of-ideas.js',     'questionBank_EOI',     False),
    ('II',  'data-info-ideas.js',              'questionBank_II',      False),
    ('CON+', 'data-conventions-ext.js',         'questionBank_CON_EXT', True),
    ('CS+',  'data-craft-structure-ext.js',     'questionBank_CS_EXT',  True),
    ('EOI+', 'data-expression-of-ideas-ext.js', 'questionBank_EOI_EXT', True),
    ('II+',  'data-info-ideas-ext.js',          'questionBank_II_EXT',  True),
]

REQUIRED = ['id', 'question', 'options', 'answer', 'difficulty', 'origin',
            'psatDifficulty', 'psatDifficultyFrom']
VALID_STATUS = (None, 'official', 'provisional')
VALID_ORIGIN = ('cb-psat89', 'cb-sat', 'book-ugsg')
VALID_DERIVATION = ('native', 'mapped-from-sat')


def extract_array(text, varname):
    """Return the array literal that follows `const <varname> =`.

    Scans to the bracket that closes it rather than assuming the array runs to
    the end of the file — the -ext files have a push() statement after it.
    Skips brackets that appear inside string literals.
    """
    m = re.search(r'\bconst\s+' + re.escape(varname) + r'\s*=\s*', text)
    if not m:
        raise ValueError(f"Could not find 'const {varname} ='")
    start = text.index('[', m.end())
    depth, i, in_str, esc = 0, start, False, False
    while i < len(text):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == in_str:
                in_str = False
        elif ch in '"\'':
            in_str = ch
        elif ch in '[{':
            depth += 1
        elif ch in ']}':
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    raise ValueError(f"Unterminated array literal for {varname}")


def load_bank(path, varname):
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        text = f.read()
    body = extract_array(text, varname)
    body = re.sub(r',(\s*[}\]])', r'\1', body)  # tolerate trailing commas
    return json.loads(body)


issues = []
warnings = []
all_ids = {}        # id -> (bank, index)
bank_totals = {}
images = set()
provisional_count = 0
aliases = {}

for code, path, varname, is_ext in FILES:
    if not os.path.exists(os.path.join(HERE, path)):
        issues.append(f"MISSING FILE {path} — run update.bat")
        continue
    try:
        data = load_bank(path, varname)
    except Exception as e:
        issues.append(f"PARSE FAIL {path}: {e}")
        continue

    bank_totals[code] = len(data)
    seen_ids = {}

    for i, q in enumerate(data):
        qid = q.get('id', f'<no-id-{i}>')
        loc = f"{code}[{i}] id={qid}"

        for field in REQUIRED:
            if field not in q or q[field] in (None, '', []):
                issues.append(f"{loc}: missing/empty field '{field}'")

        ans = q.get('answer')
        if ans not in ('A', 'B', 'C', 'D'):
            issues.append(f"{loc}: invalid answer letter '{ans}'")

        opts = q.get('options', [])
        if len(opts) != 4:
            issues.append(f"{loc}: has {len(opts)} options (expected 4)")
        else:
            for j, opt in enumerate(opts):
                expected = chr(ord('A') + j)
                if not isinstance(opt, str) or not opt.lstrip().startswith(f"{expected}."):
                    issues.append(f"{loc}: option {j} doesn't start with '{expected}.': {str(opt)[:80]!r}")

        status = q.get('difficultyStatus')
        if status not in VALID_STATUS:
            issues.append(f"{loc}: unknown difficultyStatus {status!r}")
        if status == 'provisional':
            provisional_count += 1
        if is_ext and status != 'provisional':
            warnings.append(f"{loc}: extension question without difficultyStatus='provisional'")

        if q.get('origin') not in VALID_ORIGIN:
            issues.append(f"{loc}: unknown origin {q.get('origin')!r}")
        if q.get('psatDifficulty') not in ('Easy', 'Medium', 'Hard'):
            issues.append(f"{loc}: invalid psatDifficulty {q.get('psatDifficulty')!r}")
        if q.get('psatDifficultyFrom') not in VALID_DERIVATION:
            issues.append(f"{loc}: invalid psatDifficultyFrom {q.get('psatDifficultyFrom')!r}")
        for alias in q.get('altIds') or []:
            if alias == qid:
                issues.append(f"{loc}: canonical id repeated in altIds")
            elif alias in aliases and aliases[alias] != qid:
                issues.append(f"{loc}: alias {alias} also belongs to {aliases[alias]}")
            aliases[alias] = qid

        img = q.get('image')
        if img:
            images.add(img)
            if not os.path.exists(os.path.join(HERE, img)):
                issues.append(f"{loc}: image not found on disk: {img}")

        expl = q.get('explanation', '') or ''
        m = re.search(r'Choice\s+([A-D])\s+is\s+the\s+(?:best|correct)\s+answer', expl)
        if not m:
            m = re.search(r'Choice\s+([A-D])\s+is\s+correct\b', expl)
        if m and ans in ('A', 'B', 'C', 'D'):
            mentioned = m.group(1)
            if mentioned != ans:
                issues.append(
                    f"{loc}: ANSWER MISMATCH — `answer`='{ans}' but explanation says "
                    f"'Choice {mentioned} is the best answer'"
                )
        elif ans in ('A', 'B', 'C', 'D') and expl:
            warnings.append(f"{loc}: no 'Choice X is the best answer' phrase found in explanation (couldn't cross-check)")

        if qid in seen_ids:
            issues.append(f"{loc}: duplicate ID within bank (previous at index {seen_ids[qid]})")
        seen_ids[qid] = i

        if qid in all_ids and all_ids[qid][0] != code:
            issues.append(f"{loc}: duplicate ID across banks — also in {all_ids[qid][0]}[{all_ids[qid][1]}]")
        all_ids[qid] = (code, i)

for alias, canonical in aliases.items():
    if alias in all_ids:
        issues.append(f"alias {alias} for {canonical} collides with a canonical id")

# An image sitting in assets/ that no question points at is dead weight in the
# repo, not a broken page — a warning, never an issue.
assets_dir = os.path.join(HERE, 'assets')
if os.path.isdir(assets_dir):
    on_disk = {f"assets/{n}" for n in os.listdir(assets_dir) if n.lower().endswith('.png')}
    for orphan in sorted(on_disk - images):
        warnings.append(f"assets: {orphan} is not referenced by any question")

print("=" * 60)
print("R&W QUESTION BANK INTEGRITY REPORT")
print("=" * 60)
core = sum(v for k, v in bank_totals.items() if not k.endswith('+'))
ext = sum(v for k, v in bank_totals.items() if k.endswith('+'))
for code, path, _, _ in FILES:
    print(f"  {code:5s}: {bank_totals.get(code, 0):4d}   {path}")
print(f"  {'':5s}  {'':4s}")
print(f"  Core: {core}   Extension: {ext}   Total: {core + ext}")
print(f"  Provisional difficulty: {provisional_count}")
print(f"  Images referenced: {len(images)}")
print()
print(f"Hard issues:   {len(issues)}")
print(f"Soft warnings: {len(warnings)}  (no cross-check possible — not necessarily wrong)")
print()

if issues:
    print("--- ISSUES ---")
    for x in issues:
        print(f"  ! {x}")
    print()

if warnings and len(warnings) <= 20:
    print("--- WARNINGS (first 20) ---")
    for x in warnings[:20]:
        print(f"  ? {x}")
elif warnings:
    print(f"--- WARNINGS: {len(warnings)} (suppressed; rerun with --warnings to show) ---")

if '--warnings' in sys.argv and warnings:
    print()
    print("--- ALL WARNINGS ---")
    for x in warnings:
        print(f"  ? {x}")

sys.exit(1 if issues else 0)
