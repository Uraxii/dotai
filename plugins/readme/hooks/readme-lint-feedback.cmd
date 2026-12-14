@echo off
REM Runs readme-lint-feedback.py with the first Python 3.11 or later found, on
REM Windows. Usage: readme-lint-feedback.cmd --harness codex|copilot
REM With no such Python it prints nothing. Every path exits 0, so the hook
REM never blocks an edit.

REM cmd.exe looks in the current directory before PATH, and the harness runs
REM this file from the repository. The probes and the run happen from this
REM folder instead, so a py.bat or python.cmd in the repository never runs.
REM A probe reports by exit code only, and only the run reads stdin.
REM call returns even when the Python is a .bat or .cmd shim, such as
REM pyenv-win's, where a bare run would end this script.
REM Delayed expansion stays off, so a ! in the plugin path stays text.
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 0
set "PYTHON="
for %%C in ("py -3" "py -3.14" "py -3.13" "py -3.12" "py -3.11" "python" "python3") do if not defined PYTHON call %%~C -I -c "import sys; sys.exit(sys.version_info < (3, 11))" <nul >nul 2>nul && set "PYTHON=%%~C"
REM The script name is relative because call expands percent signs again and
REM doubles carets, which breaks an absolute path that holds them.
if defined PYTHON call %PYTHON% -I readme-lint-feedback.py %1 %2 2>nul
popd
exit /b 0
