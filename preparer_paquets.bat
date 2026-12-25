@echo off
rem Sans accents : cmd les lit mal dans les fichiers .bat
rem A lancer AVEC Internet, avant le hackathon : prend les paquets Python
rem pour pouvoir installer OcTopus sans Internet.
chcp 65001 >nul
cd /d "%~dp0"
python -m pip download --disable-pip-version-check --only-binary=:all: -r requirements.txt -d paquets
if errorlevel 1 (
    echo Le telechargement a echoue. Verifiez la connexion Internet.
) else (
    echo Paquets prets dans le dossier paquets. Copiez tout le dossier OcTopus sur le PC de secours.
)
pause
