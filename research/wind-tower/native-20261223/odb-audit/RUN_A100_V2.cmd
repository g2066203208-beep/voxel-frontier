@echo off
cd /d "%~dp0"
set TEMP=%CD%\scratch
set TMP=%TEMP%
if not exist scratch mkdir scratch
if not exist audit_v2 mkdir audit_v2
if not exist audit_v1\verified.json exit /b 2
if not exist A100_I7R_audit.zip exit /b 3
call abaqus cae noGUI=modes_v2.py > modes_v2.log 2>&1
if errorlevel 1 exit /b 4
..\Pair20261220\runtime\python.exe -B process_v2.py > process_v2.log 2>&1
if errorlevel 1 exit /b 5
..\Pair20261220\runtime\python.exe -B package_v2.py
exit /b %errorlevel%

