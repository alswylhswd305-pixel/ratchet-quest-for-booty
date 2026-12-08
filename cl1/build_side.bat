@echo off
rem Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
rem SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
rem [claude 2026-12-07] build_side.bat TAG [side_link.py args...]  -- new-named BCES00301 side exe from Salem's wws3 object tree
rem (inf2\wws1\bld is only READ). Example:
rem   build_side.bat cl1d --add src\sys_cond_bces00301.c@runtime\syscalls\sys_cond.c
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 90
set "PATH=C:\Users\souds\Documents\Codex\2026-10-28\task\llvm_portable\unpacked\clang+llvm-23.1.4-x86_64-pc-windows-msvc\bin;C:\Users\souds\AppData\Local\Programs\Python\Python312;%PATH%"
cd /d "%~dp0"
python side_link.py %* --bld "%~dp0..\inf2\wws1\bld" || exit /b 92
echo SIDE_BUILD_OK
