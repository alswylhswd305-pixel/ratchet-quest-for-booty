@echo off
rem Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
rem SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
rem [claude 2026-12-07] test_saud_rsx_vbase.bat -- builds cl1\tools\test_saud_rsx_vbase.c into cl1\bld_vbase_test\ and runs it
rem twice: with the vertex-base handling on, and with SAUD_VBASE_OFF=1. Prints ALL OK twice; exit 0 = both passed.
rem Writes only into cl1\bld_vbase_test\. Nothing is deleted.
rem Portable paths (2026-12-17): SAUD_VCVARS = full path of vcvars64.bat (optional). Otherwise the Visual Studio 2022
rem Build Tools / Community / Professional / Enterprise defaults under %ProgramFiles(x86)% are tried; if none is found
rem and cl.exe is already on PATH (Developer Command Prompt), the script continues; otherwise it stops with a message.
set "VCV="
if defined SAUD_VCVARS set "VCV=%SAUD_VCVARS%"
if not defined VCV for %%E in (BuildTools Community Professional Enterprise) do if not defined VCV if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\%%E\VC\Auxiliary\Build\vcvars64.bat" set "VCV=%ProgramFiles(x86)%\Microsoft Visual Studio\2022\%%E\VC\Auxiliary\Build\vcvars64.bat"
if defined VCV (call "%VCV%" >nul || exit /b 90) else (where cl >nul 2>nul || (echo ERROR: vcvars64.bat not found. Set SAUD_VCVARS to its full path, or run this script from a Visual Studio Developer Command Prompt. & exit /b 90))
rem SAUD_LLVM_BIN = folder with clang-cl.exe (optional; not needed if clang-cl is already on PATH).
if defined SAUD_LLVM_BIN set "PATH=%SAUD_LLVM_BIN%;%PATH%"
where clang-cl >nul 2>nul || (echo ERROR: clang-cl not found on PATH. Set SAUD_LLVM_BIN to the LLVM bin folder. & exit /b 90)
cd /d "%~dp0"
if not exist "..\bld_vbase_test" mkdir "..\bld_vbase_test"
clang-cl /nologo /W3 /O1 "/Fo..\bld_vbase_test\test_saud_rsx_vbase.obj" "/Fe..\bld_vbase_test\test_saud_rsx_vbase.exe" test_saud_rsx_vbase.c || exit /b 91
set SAUD_VBASE_OFF=
"..\bld_vbase_test\test_saud_rsx_vbase.exe" || exit /b 92
set SAUD_VBASE_OFF=1
"..\bld_vbase_test\test_saud_rsx_vbase.exe" off || exit /b 93
set SAUD_VBASE_OFF=
echo VBASE_TEST_OK
