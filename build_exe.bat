@echo off
setlocal
chcp 65001 >nul

cd /d "%~dp0"
set "PROJECT_ROOT=%CD%"
set "BUILD_ROOT=%TEMP%\favextract_build"
set "DIST_ROOT=%BUILD_ROOT%\dist"
set "WORK_ROOT=%BUILD_ROOT%\build"
set "VENV_ROOT=%BUILD_ROOT%\.venv"
set "PYTHON_EXE=%VENV_ROOT%\Scripts\python.exe"
set "ICON=%PROJECT_ROOT%\FavExtract.ico"

if not exist "%BUILD_ROOT%" mkdir "%BUILD_ROOT%"
if not exist "%PYTHON_EXE%" (
  python -m venv "%VENV_ROOT%"
  if errorlevel 1 exit /b 1
)

"%PYTHON_EXE%" -m pip show pyinstaller >nul 2>nul
if errorlevel 1 (
  "%PYTHON_EXE%" -m pip install --upgrade pip pyinstaller
  if errorlevel 1 exit /b 1
)

if exist "%PROJECT_ROOT%\FavExtract.spec" (
  "%PYTHON_EXE%" -m PyInstaller --noconfirm --clean ^
    --distpath "%DIST_ROOT%" ^
    --workpath "%WORK_ROOT%" ^
    "%PROJECT_ROOT%\FavExtract.spec"
) else (
  "%PYTHON_EXE%" -m PyInstaller --noconfirm --clean --windowed --onefile ^
    --name FavExtract ^
    --icon "%ICON%" ^
    --distpath "%DIST_ROOT%" ^
    --workpath "%WORK_ROOT%" ^
    --specpath "%BUILD_ROOT%" ^
    "%PROJECT_ROOT%\FavoritenExtraktor.py"
)

if errorlevel 1 exit /b 1

if not exist "%PROJECT_ROOT%\dist" mkdir "%PROJECT_ROOT%\dist"
copy /Y "%DIST_ROOT%\FavExtract.exe" "%PROJECT_ROOT%\dist\FavExtract.exe" >nul

echo Built "%PROJECT_ROOT%\dist\FavExtract.exe"
endlocal
