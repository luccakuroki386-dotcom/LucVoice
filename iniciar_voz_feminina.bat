@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (echo Rode instalar_windows.bat primeiro. & pause & exit /b 1)
call .venv\Scripts\activate.bat
if not exist configs\inuse\config.json python preparar_voz.py
if not exist configs\inuse\config.json (pause & exit /b 1)
python real-time-gui.py
pause
