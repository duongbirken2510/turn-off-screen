@echo off
setlocal
chcp 65001 >nul
title Turn Off Screen - Windows Uninstaller

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
set "PY_SCRIPT=%SCRIPT_DIR%\kem_screen_guard.py"

echo Stopping Turn Off Screen Tray Watchdog and Hard Lock (if active)...
python -c "import ctypes; u=ctypes.windll.user32; [u.PostMessageW(h, 0x0010, 0, 0) for cls in ('KemHardLockWindow','KemTrayWatchdogWindow') for h in [u.FindWindowW(cls, None)] if h]" >nul 2>&1

echo Removing Windows Startup registration...
python "%PY_SCRIPT%" startup off >nul 2>&1

echo Removing Desktop and Start Menu shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$desk = [Environment]::GetFolderPath('Desktop'); " ^
  "$startMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Turn Off Screen'; " ^
  "Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk 'Turn Off Screen.lnk'); " ^
  "Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk 'Turn Off Screen (Soft Mode).lnk'); " ^
  "Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk 'Hard Screen Lock (Press Key to Wake).lnk'); " ^
  "Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $desk 'Turn Off Screen 24-7 Tray Guard.lnk'); " ^
  "Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $startMenu"

echo Uninstalled Turn Off Screen shortcuts and auto-start cleanly.
pause
