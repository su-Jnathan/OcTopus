@echo off
rem Sans accents : cmd les lit mal dans les fichiers .bat
chcp 65001 >nul
cd /d "%~dp0"
echo Installation d'OcTopus...

where python >nul 2>nul
if errorlevel 1 (
    echo Python est introuvable. Installez-le depuis python.org en cochant "Add python.exe to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto echec

if exist "paquets\*.whl" (
    echo Installation sans Internet, depuis le dossier paquets.
    .venv\Scripts\python -m pip install --disable-pip-version-check --no-index --find-links paquets -r requirements.txt
) else (
    echo Dossier paquets absent : installation depuis Internet.
    .venv\Scripts\python -m pip install --disable-pip-version-check -r requirements.txt
)
if errorlevel 1 goto echec

echo.
echo Installation terminee. Lancez maintenant lancer.bat
if not "%1"=="auto" pause
exit /b 0

:echec
echo.
echo L'installation a echoue. Consultez la partie Depannage du README.
pause
exit /b 1
