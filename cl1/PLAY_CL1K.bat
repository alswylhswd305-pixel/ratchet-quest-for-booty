@echo off
if not "%1"=="min" (start "" /min "%~f0" min & exit /b)
rem Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
rem SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
rem Play Ratchet & Clank QfB (BCES00301) with side exe cl1k, controller and keyboard on, own play sandbox.
rem Portable paths (2026-12-17): SAUD_WORK_DIR = the SAUD_Universal_Recomp work folder (it contains BCES00301\).
rem If SAUD_WORK_DIR is not set, the nearest folder above this script that holds BCES00301\BCES00301 or BCES00301\cl1 is used;
rem if there is none, the folder above cl1\ is used (repository layout). SAUD_GAME_DIR / SAUD_PLAY_SANDBOX override W / SB.
set "WD=%SAUD_WORK_DIR%"
if not defined WD for %%I in ("%~dp0.") do set "WD=%%~fI"
if not defined SAUD_WORK_DIR call :findwd
set "W=%WD%\BCES00301\BCES00301"
set "SB=%WD%\BCES00301\ab_E_inf3\play_sandbox"
if defined SAUD_GAME_DIR set "W=%SAUD_GAME_DIR%"
if defined SAUD_PLAY_SANDBOX set "SB=%SAUD_PLAY_SANDBOX%"
if not exist "%W%\build\SAUD_PS3_BCES00301_cl1k.exe" (
  echo ERROR: side exe not found: "%W%\build\SAUD_PS3_BCES00301_cl1k.exe"
  echo Set SAUD_WORK_DIR to the work folder that contains BCES00301\, or SAUD_GAME_DIR to the BCES00301\BCES00301 folder.
  exit /b 2
)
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
exit /b %errorlevel%

rem find the work folder: walk up from this script until a folder holds BCES00301\BCES00301 or BCES00301\cl1
:findwd
for %%I in ("%WD%\..") do set "WDUP=%%~fI"
if exist "%WD%\BCES00301\BCES00301\" exit /b 0
if exist "%WD%\BCES00301\cl1\" exit /b 0
if /I "%WDUP%"=="%WD%" (for %%I in ("%~dp0..") do set "WD=%%~fI" & exit /b 0)
set "WD=%WDUP%"
goto findwd

