@echo off
echo ====================================
echo Daily Standup Bot - Tam Baslat
echo ====================================
echo.
echo 1. Ngrok baslatiliyor...
start "Ngrok" cmd /k "cd /d C:\Users\oguny\Desktop && ngrok.exe http 8000"
timeout /t 3 /nobreak >nul

echo 2. Uygulama baslatiliyor...
start "Daily Standup Bot" cmd /k "cd /d %~dp0 && call venv\Scripts\activate && python run.py"

echo.
echo ====================================
echo Her iki servis de baslatildi!
echo ====================================
echo.
echo Ngrok URL: https://dashboard.ngrok.com/endpoints
echo API: http://localhost:8000
echo.
echo Kapatmak icin her iki pencereyi de kapatin.
echo.
pause
