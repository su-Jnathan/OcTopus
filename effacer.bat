@echo off
rem Sans accents : cmd les lit mal dans les fichiers .bat
chcp 65001 >nul
cd /d "%~dp0"
.venv\Scripts\python -m serveur.effacer
pause
