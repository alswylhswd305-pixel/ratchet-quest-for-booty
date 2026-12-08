@echo off
rem Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
rem SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
rem [claude 2026-12-07] test_saud_rsx_vbase.bat -- builds cl1\tools\test_saud_rsx_vbase.c into cl1\bld_vbase_test\ and runs it
rem twice: with the vertex-base handling on, and with SAUD_VBASE_OFF=1. Prints ALL OK twice; exit 0 = both passed.
rem Writes only into cl1\bld_vbase_test\. Nothing is deleted.
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 90
set "PATH=C:\Users\souds\Documents\Codex\2026-10-28\task\llvm_portable\unpacked\clang+llvm-23.1.4-x86_64-pc-windows-msvc\bin;%PATH%"
cd /d "%~dp0"
if not exist "..\bld_vbase_test" mkdir "..\bld_vbase_test"
clang-cl /nologo /W3 /O1 "/Fo..\bld_vbase_test\test_saud_rsx_vbase.obj" "/Fe..\bld_vbase_test\test_saud_rsx_vbase.exe" test_saud_rsx_vbase.c || exit /b 91
set SAUD_VBASE_OFF=
"..\bld_vbase_test\test_saud_rsx_vbase.exe" || exit /b 92
set SAUD_VBASE_OFF=1
"..\bld_vbase_test\test_saud_rsx_vbase.exe" off || exit /b 93
set SAUD_VBASE_OFF=
echo VBASE_TEST_OK
