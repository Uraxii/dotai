@echo off
REM Runs readme-lint-feedback.py with the first Python 3.11 or later found, on
REM Windows. Usage: readme-lint-feedback.cmd --harness codex|copilot
REM With no such Python it prints nothing. Every path exits 0, so the hook
REM never blocks an edit.

REM Only a Python that passes the check is given the payload, so stdin is read
REM once. "call" returns here even when the Python is a .bat or .cmd shim.
setlocal
call py -3 -I -c "import sys; sys.exit(sys.version_info < (3, 11))" <nul >nul 2>&1 && (set "PYTHON=py -3" & goto run)
call python -I -c "import sys; sys.exit(sys.version_info < (3, 11))" <nul >nul 2>&1 && (set "PYTHON=python" & goto run)
call python3 -I -c "import sys; sys.exit(sys.version_info < (3, 11))" <nul >nul 2>&1 && (set "PYTHON=python3" & goto run)
exit /b 0

:run
call %PYTHON% -I "%~dp0readme-lint-feedback.py" %1 %2 2>nul
exit /b 0
