@echo off
setlocal
cd /d "%~dp0"
py -3.12 -c "import sys" >nul 2>&1
if not errorlevel 1 goto python312
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto defaultpython
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 goto missing
py -3 launch.py
goto done
:defaultpython
python launch.py
goto done
:python312
py -3.12 launch.py
:done
if not errorlevel 1 exit /b 0
echo Check the error above.
pause
exit /b 1
:missing
echo Please install Python 3.12 x64 for Windows with pip and the Python launcher.
pause
exit /b 1
