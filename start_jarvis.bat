@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
    set "PYTHON_CMD=py -3"
) else (
    where python >nul 2>nul
    if not errorlevel 1 (
        set "PYTHON_CMD=python"
    ) else (
        echo Python bulunamadi. Python'in PATH'e ekli oldugundan emin olun.
        pause
        exit /b 1
    )
)

echo [1/2] Kurulum baslatiliyor...
%PYTHON_CMD% setup.py
if errorlevel 1 (
    echo Setup basarisiz oldu.
    pause
    exit /b %errorlevel%
)

echo [2/2] Ana program baslatiliyor...
%PYTHON_CMD% main.py
exit /b %errorlevel%
