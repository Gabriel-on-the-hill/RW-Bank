@echo off
REM Refresh the question banks from the Mastery App.
REM Double-click this file (or run it from a terminal in the RW-Search folder).

setlocal
pushd "%~dp0"

set "SRC=..\MasteryApp"
set "MISSING=0"

if not exist "%SRC%\data-conventions.js"        set "MISSING=1"
if not exist "%SRC%\data-craft-structure.js"    set "MISSING=1"
if not exist "%SRC%\data-expression-of-ideas.js" set "MISSING=1"
if not exist "%SRC%\data-info-ideas.js"         set "MISSING=1"

if "%MISSING%"=="1" (
  echo.
  echo  [ERROR] Could not find the Mastery App data files at:
  echo          %CD%\%SRC%
  echo.
  echo  Make sure the MasteryApp folder sits next to the RW-Search folder.
  echo.
  popd
  pause
  exit /b 1
)

copy /Y "%SRC%\data-conventions.js"         "." >nul
copy /Y "%SRC%\data-craft-structure.js"     "." >nul
copy /Y "%SRC%\data-expression-of-ideas.js" "." >nul
copy /Y "%SRC%\data-info-ideas.js"          "." >nul

echo.
echo  [OK] Question banks refreshed from MasteryApp.
echo       - data-conventions.js
echo       - data-craft-structure.js
echo       - data-expression-of-ideas.js
echo       - data-info-ideas.js
echo.
echo  If you publish via GitHub Pages, remember to commit and push:
echo      git add data-*.js
echo      git commit -m "Refresh question banks"
echo      git push
echo.

popd
pause
