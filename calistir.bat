@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo Python bulunamadi. Python 3.9+ kurulu oldugundan emin olun.
        pause
        exit /b 1
    )
    py -3 main.py
) else (
    python main.py
)
if errorlevel 1 (
    echo.
    echo Uygulama kapandi. MongoDB'nin calistigindan emin olun.
    pause
)
