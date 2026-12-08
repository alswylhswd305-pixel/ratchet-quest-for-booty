@echo off
if not "%1"=="min" (start "" /min "%~f0" min & exit /b)
rem Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
rem SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
rem Play Ratchet & Clank QfB (BCES00301) with side exe cl1k, controller and keyboard on, own play sandbox.
set W=C:\Users\souds\Documents\Codex\ps3recomp-v020-test\SAUD_Universal_Recomp\BCES00301\BCES00301
set SB=C:\Users\souds\Documents\Codex\ps3recomp-v020-test\SAUD_Universal_Recomp\BCES00301\ab_E_inf3\play_sandbox
if not exist "%SB%\cwd" mkdir "%SB%\cwd"
set PS3_VFS_ROOT=%W%\game
set PS3_HDD0_ROOT=%SB%\hdd0
set PS3_HDD1_ROOT=%SB%\hdd1
set PS3_GAMEDATA_ROOT=%SB%\gamedata
set PS3_SAVEDATA_DIR=%SB%\saves
set PS3_TITLE=SAUD Play cl1k - BCES00301
set PS3_HLE_UNRESOLVED=fail
set MSGDIALOG_ANSWER=yes
set SAUD_SETTINGS_OFF=1
set SAUD_WINDOWED=1
cd /d "%SB%\cwd"
"%W%\build\SAUD_PS3_BCES00301_cl1k.exe" "%W%\game\PS3_GAME\USRDIR\EBOOT.elf" > "%SB%\play_last.log" 2>&1

