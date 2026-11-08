@echo off
title Turn Off Screen - Windows Installer & Launcher
set SCRIPT_DIR=%~dp0
set PY_SCRIPT=%SCRIPT_DIR%kem_screen_guard.py

echo Configuring Windows Power Plan (Disable Sleep & Set Lid-Close to Do Nothing)...
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg /change standby-timeout-ac 0
powercfg /change standby-timeout-dc 0
powercfg /setactive SCHEME_CURRENT

echo Creating Desktop Shortcut for Turn Off Screen...
powershell -NoProfile -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Turn Off Screen.lnk'); $s.TargetPath = 'pythonw.exe'; $s.Arguments = '\"%PY_SCRIPT%\" soft-off'; $s.WorkingDirectory = '%SCRIPT_DIR%'; $s.IconLocation = 'shell32.dll,27'; $s.Save()"

echo Done! A "Turn Off Screen" shortcut has been created on your Windows Desktop.
python "%PY_SCRIPT%" status
pause
