@echo off
setlocal
echo ========================================================
echo   Asset Ledger Protocol (ALP) - Windows Uninstaller
echo ========================================================
echo.

set "SCRIPT_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%install.ps1" -Uninstall

echo.
pause
