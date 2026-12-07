@echo off
setlocal
echo ========================================================
echo   Asset Ledger Protocol (ALP) - Windows Installer
echo ========================================================
echo.

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%git-alp" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%install.ps1" -DesktopShortcut -LocalFile "%SCRIPT_DIR%git-alp"
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%install.ps1" -DesktopShortcut
)

echo.
if %errorlevel% neq 0 (
    echo [ALP] Installation encountered an error.
) else (
    echo [ALP] Done! Double-click "ALP Studio" on your Desktop anytime to launch the Web GUI.
)
pause
