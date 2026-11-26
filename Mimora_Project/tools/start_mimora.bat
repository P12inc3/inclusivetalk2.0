@echo off
start http://localhost:8765/
cd /d "%~dp0\.."
if exist "app\server.py" (
    where python >nul 2>nul
    if %errorlevel%==0 (
        start /b python "app\server.py" 8765
    )
)
exit
