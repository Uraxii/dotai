@echo off
REM Runs readme-lint-feedback.py with the first Python 3.11 or later found, on
REM Windows. Usage: readme-lint-feedback.cmd --harness codex|copilot
REM With no such Python it prints nothing. Every path exits 0, so the hook
REM never blocks an edit.

REM cmd.exe looks in the current directory before PATH, and the harness runs
REM this file from the repository. The probes run from this folder instead,
REM and each prints the full path of its Python, so a py.bat or python.cmd in
REM the repository never runs. Only a Python that passes the check is given
REM the payload, so stdin is read once.
setlocal
pushd "%~dp0" || exit /b 0
set "PYTHON="
for %%C in ("py -3" "py -3.14" "py -3.13" "py -3.12" "py -3.11" "python" "python3") do if not defined PYTHON call :probe %%~C
popd
if not defined PYTHON exit /b 0
"%PYTHON%" -I "%~dp0readme-lint-feedback.py" %1 %2 2>nul
exit /b 0

:probe
for /f "usebackq delims=" %%P in (`%* -I -c "import sys; print(sys.executable if sys.version_info >= (3, 11) else '')" ^<nul 2^>nul`) do set "PYTHON=%%P"
exit /b 0
