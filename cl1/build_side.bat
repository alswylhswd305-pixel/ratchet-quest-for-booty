@echo off
rem Copyright (C) 2026 Saud Hamad Alsuwailih (alswylhswd305-pixel)
rem SPDX-License-Identifier: AGPL-3.0-or-later OR LicenseRef-SAUD-Commercial
rem [claude 2026-12-07] build_side.bat TAG [side_link.py args...]  -- new-named BCES00301 side exe from Salem's wws3 object tree
rem (inf2\wws1\bld is only READ). Example:
rem   build_side.bat cl1d --add src\sys_cond_bces00301.c@runtime\syscalls\sys_cond.c
rem Portable paths (2026-12-17): SAUD_VCVARS = full path of vcvars64.bat (optional). Otherwise the Visual Studio 2022
rem Build Tools / Community / Professional / Enterprise defaults under %ProgramFiles(x86)% are tried; if none is found
rem and cl.exe is already on PATH (Developer Command Prompt), the script continues; otherwise it stops with a message.
set "VCV="
if defined SAUD_VCVARS set "VCV=%SAUD_VCVARS%"
if not defined VCV for %%E in (BuildTools Community Professional Enterprise) do if not defined VCV if exist "%ProgramFiles(x86)%\Microsoft Visual Studio\2022\%%E\VC\Auxiliary\Build\vcvars64.bat" set "VCV=%ProgramFiles(x86)%\Microsoft Visual Studio\2022\%%E\VC\Auxiliary\Build\vcvars64.bat"
if defined VCV (call "%VCV%" >nul || exit /b 90) else (where cl >nul 2>nul || (echo ERROR: vcvars64.bat not found. Set SAUD_VCVARS to its full path, or run this script from a Visual Studio Developer Command Prompt. & exit /b 90))
rem SAUD_LLVM_BIN = folder with clang-cl.exe (optional; not needed if clang-cl is already on PATH).
rem SAUD_PYTHON_DIR = folder with python.exe (optional; not needed if python is already on PATH).
if defined SAUD_LLVM_BIN set "PATH=%SAUD_LLVM_BIN%;%PATH%"
if defined SAUD_PYTHON_DIR set "PATH=%SAUD_PYTHON_DIR%;%PATH%"
where clang-cl >nul 2>nul || (echo ERROR: clang-cl not found on PATH. Set SAUD_LLVM_BIN to the LLVM bin folder. & exit /b 90)
where python >nul 2>nul || (echo ERROR: python not found on PATH. Set SAUD_PYTHON_DIR to the Python folder. & exit /b 90)
cd /d "%~dp0"
python side_link.py %* --bld "%~dp0..\inf2\wws1\bld" || exit /b 92
echo SIDE_BUILD_OK
