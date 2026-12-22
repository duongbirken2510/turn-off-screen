@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
title Turn Off Screen - Windows Native Installer (Tray + Global Hotkeys + 24/7 Guard)

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
set "PY_SCRIPT=%SCRIPT_DIR%\kem_screen_guard.py"

echo ======================================================================
echo   Turn Off Screen - Windows Native 24/7 Server Guard Installer
echo ======================================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.8+ was not found in PATH.
    echo Please install Python from https://www.python.org/ and check "Add Python to PATH".
    pause
    exit /b 1
)

for /f "usebackq delims=" %%P in (`python -c "import sys; print(sys.executable)"`) do set "PYTHON_EXE=%%P"
for /f "usebackq delims=" %%W in (`python -c "from pathlib import Path; import sys; p=Path(sys.executable); pw=p.with_name('pythonw.exe'); print(pw if pw.exists() else p)"`) do set "PYTHONW_EXE=%%W"

echo [1/5] Generating 32-bit custom Windows icons (.ico)...
"%PYTHON_EXE%" "%PY_SCRIPT%" icons

echo [2/5] Configuring Windows Power Plan (Disable Idle Sleep ^& Lid-Close = Do Nothing)...
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0 >nul 2>&1
powercfg /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0 >nul 2>&1
powercfg /change standby-timeout-ac 0 >nul 2>&1
powercfg /change standby-timeout-dc 0 >nul 2>&1
powercfg /setactive SCHEME_CURRENT >nul 2>&1

echo [3/5] Enabling Launch at Windows Startup (HKCU Run)...
"%PYTHON_EXE%" "%PY_SCRIPT%" startup on

echo [4/5] Creating Desktop ^& Start Menu Shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$desk = [Environment]::GetFolderPath('Desktop'); " ^
  "$startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Turn Off Screen'; " ^
  "New-Item -ItemType Directory -Force -Path $startMenu | Out-Null; " ^
  "$items = @( " ^
  "  @{ Name='Turn Off Screen (Soft Mode).lnk'; Args='soft-off'; Icon='%SCRIPT_DIR%\assets\soft_off.ico'; Desc='Turn off screen immediately (move mouse or press key to wake)' }, " ^
  "  @{ Name='Hard Screen Lock (Press Key to Wake).lnk'; Args='hard-off'; Icon='%SCRIPT_DIR%\assets\hard_off.ico'; Desc='Hard screen lock: ignores mouse bumps, press any key to wake' }, " ^
  "  @{ Name='Turn Off Screen 24-7 Tray Guard.lnk'; Args='watchdog'; Icon='%SCRIPT_DIR%\assets\guard_ok.ico'; Desc='Start 24/7 System Tray Guard & Global Hotkeys (Ctrl+Alt+O/K/S)' } " ^
  "); " ^
  "foreach ($it in $items) { " ^
  "  foreach ($dir in @($desk, $startMenu)) { " ^
  "    $lnk = $ws.CreateShortcut((Join-Path $dir $it.Name)); " ^
  "    $lnk.TargetPath = '%PYTHONW_EXE%'; " ^
  "    $lnk.Arguments = '\"%PY_SCRIPT%\" ' + $it.Args; " ^
  "    $lnk.WorkingDirectory = '%SCRIPT_DIR%'; " ^
  "    $lnk.IconLocation = $it.Icon; " ^
  "    $lnk.Description = $it.Desc; " ^
  "    $lnk.Save(); " ^
  "  } " ^
  "}"

echo [5/5] Starting 24/7 System Tray Guard ^& Global Hotkeys (Ctrl+Alt+O / K / S)...
start "" "%PYTHONW_EXE%" "%PY_SCRIPT%" watchdog
timeout /t 1 /nobreak >nul

echo.
echo ======================================================================
echo   Installation Complete!
echo   - System Tray Icon: Active in bottom-right Windows tray (EN / VI)
echo   - Ctrl + Alt + O  : Soft Screen Off (move mouse or press key to wake)
echo   - Ctrl + Alt + K  : Hard Screen Lock (mouse ignored, press key to wake)
echo   - Ctrl + Alt + S  : Show System ^& Network Guard Status
echo ======================================================================
echo.
"%PYTHON_EXE%" "%PY_SCRIPT%" status
echo.
pause
