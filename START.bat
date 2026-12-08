@echo off
cd /d "%~dp0"
if exist "dist\FavExtract.exe" (
    start "" "dist\FavExtract.exe"
    exit /b 0
)
if exist "FavExtract.exe" (
    start "" "FavExtract.exe"
    exit /b 0
)
python "FavoritenExtraktor.py"
pause
