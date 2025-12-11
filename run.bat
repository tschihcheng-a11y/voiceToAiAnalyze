@echo off
chcp 65001 >nul
echo ========================================
echo Voice to Text Converter
echo ========================================
echo.
echo Checking Python version...
py -3.11 --version
echo.
echo Running voiceDetect.py with Python 3.11...
echo.
py -3.11 ui.py
echo.
echo ========================================
pause
