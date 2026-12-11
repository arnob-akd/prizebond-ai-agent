@echo off
set PYTHONUTF8=1
cd /d "%~dp0"
:loop
echo [%date% %time%] Starting the bot...
"venv\Scripts\python.exe" telegram_bot.py
echo [%date% %time%] The bot stopped. Restarting in 10 seconds. To stop for good: press Ctrl+C, then Y.
timeout /t 10 /nobreak > nul
goto loop