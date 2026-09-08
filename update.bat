@echo off
REM Refresh the question banks from the Mastery App.
REM Double-click this file (or run it from a terminal in the RW-Search folder).
REM
REM Eight bank files, not four: each data-X-ext.js ends by pushing itself into the
REM core bank, so a core file copied without its -ext partner silently drops
REM questions and a -ext file copied without its core file does nothing at all.
REM Copy them as a set.

setlocal
pushd "%~dp0"

set "SRC=..\MasteryApp"
set "MISSING=0"

for %%F in (
  data-conventions.js
  data-craft-structure.js
  data-expression-of-ideas.js
  data-info-ideas.js
  data-conventions-ext.js
  data-craft-structure-ext.js
  data-expression-of-ideas-ext.js
  data-info-ideas-ext.js
) do (
  if not exist "%SRC%\%%F" set "MISSING=1"
)

if "%MISSING%"=="1" (
  echo.
  echo  [ERROR] Could not find all eight Mastery App data files at:
  echo          %CD%\%SRC%
  echo.
  echo  Make sure the MasteryApp folder sits next to the RW-Search folder,
  echo  and that it has both the core and the -ext banks.
  echo.
  popd
  pause
  exit /b 1
)

for %%F in (
  data-conventions.js
  data-craft-structure.js
  data-expression-of-ideas.js
  data-info-ideas.js
  data-conventions-ext.js
  data-craft-structure-ext.js
  data-expression-of-ideas-ext.js
  data-info-ideas-ext.js
) do (
  copy /Y "%SRC%\%%F" "." >nul
)

REM The chart images. Questions with an "image" field render it, and a missing
REM file shows a broken figure over a passage that is only an OCR transcript
REM of the chart -- unanswerable rather than merely ugly.
if not exist "assets" mkdir "assets"
if exist "%SRC%\assets" (
  xcopy /Y /Q "%SRC%\assets\*.png" "assets\" >nul
)

echo.
echo  [OK] Question banks refreshed from MasteryApp.
echo       - data-conventions.js          + -ext
echo       - data-craft-structure.js      + -ext
echo       - data-expression-of-ideas.js  + -ext
echo       - data-info-ideas.js           + -ext
echo       - assets\ (chart images)
echo.
echo  Check the copy before you publish it:
echo      python verify.py
echo.
echo  If you publish via GitHub Pages, remember to commit and push:
echo      git add data-*.js assets
echo      git commit -m "Refresh question banks"
echo      git push
echo.

popd
pause
