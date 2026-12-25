@echo off
rem Sans accents : cmd les lit mal dans les fichiers .bat
chcp 65001 >nul
title OcTopus - serveur
cd /d "%~dp0"

rem Premier lancement : on installe ce qu'il faut.
.venv\Scripts\python -c "import fastapi, uvicorn, websockets" >nul 2>nul
if errorlevel 1 call "%~dp0installer.bat" auto
if errorlevel 1 exit /b 1

.venv\Scripts\python -m serveur
echo.
echo OcTopus est arrete.
pause
