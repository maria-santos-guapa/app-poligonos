@echo off
rem Lanzador de Windows para Ctrl+Shift+B: usa el Python que encuentre.
rem No necesita conda ni paquetes (el script solo usa la libreria estandar).
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
python --version >nul 2>nul
if %errorlevel%==0 (
  python "%~dp0build.py" %*
  exit /b
)
py -3 --version >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0build.py" %*
  exit /b
)
echo ERROR: No encontre Python. Instalalo con:  winget install Python.Python.3.12
echo y cierra y vuelve a abrir VSCode.
exit /b 1
