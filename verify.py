"""
Verify integrity of the four R&W question banks.

Checks every question for:
  1. Answer letter is A, B, C, or D.
  2. Exactly 4 options, labeled A./B./C./D. in order.
  3. The explanation text agrees with the `answer` field
     (looks for "Choice X is the best answer" / "Choice X is correct").
  4. No duplicate IDs within a bank or across banks.
  5. Required fields present and non-empty.
"""

import json, re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))

FILES = [
    ('CON', 'data-conventions.js',         'questionBank_CON'),
    ('CS',  'data-craft-structure.js',     'questionBank_CS'),
    ('EOI', 'data-expression-of-ideas.js', 'questionBank_EOI'),
    ('II',  'data-info-ideas.js',          'questionBank_II'),
]

REQUIRED = ['id', 'question', 'options', 'answer']

def load_bank(path, varname):
    with open(os.path.join(HERE, path), encoding='utf-8') as f:
        text = f.read()
    m = re.match(r'^\s*const\s+' + re.escape(varname) + r'\s*=\s*', text)
    if not m:
        raise SystemExit(f"Could not find 'const {varname} =' in {path}")
    body = text[m.end():].strip()
    if body.endswith(';'):
        body = body[:-1].strip()
    body = re.sub(r',(\s*[}\]])', r'\1', body)  # tolerate trailing commas
    return json.loads(body)

issues = []
warnings = []
all_ids = {}        # id -> (bank, index)
bank_totals = {}

for code, path, varname in FILES:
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

print("=" * 60)
print("R&W QUESTION BANK INTEGRITY REPORT")
print("=" * 60)
for code, _, _ in FILES:
    print(f"  {code:4s}: {bank_totals.get(code, 0)} questions")
print(f"  Total: {sum(bank_totals.values())}")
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
