@echo off
setlocal
rem Construit LeFinisseur.exe en local. Python 3.12 recommande (les versions plus recentes peuvent produire un exe qui plante).
rem Builds LeFinisseur.exe locally. Python 3.12 recommended (newer versions may produce a crashing exe).
rem Optionnel : l'executable officiel est construit par GitHub Actions a chaque release.

set "PY="
call :try "py -3.12"
if not defined PY call :try "py -3"
if not defined PY call :try "python"
if not defined PY goto nopython

echo Python utilise / Python used :
%PY% --version
if not "%PY%"=="py -3.12" (
  echo.
  echo [!] Python 3.12 n'est pas installe : l'executable construit peut ne pas fonctionner.
  echo     Pour l'installer : py install 3.12   ^(ou https://www.python.org/downloads/^)
  echo [!] Python 3.12 is not installed: the built exe may not work.
  echo     To install it: py install 3.12   ^(or https://www.python.org/downloads/^)
  echo.
)

%PY% -m pip install --upgrade pip pyinstaller
if errorlevel 1 goto fail
%PY% -m PyInstaller --onefile --console --name LeFinisseur gw2_nearly_done.py
if errorlevel 1 goto fail
if not exist dist\LeFinisseur.exe goto fail

echo.
echo OK - Executable : dist\LeFinisseur.exe
pause
exit /b 0

:try
rem Le lanceur "py" renvoie un code de succes meme sans runtime : on verifie donc la sortie reelle.
set "OUT="
for /f "delims=" %%v in ('%~1 -c "import sys;print(sys.version_info[0])" 2^>nul') do set "OUT=%%v"
if "%OUT%"=="3" set "PY=%~1"
exit /b 0

:nopython
echo [ERREUR] Python est introuvable. Installez Python 3.12 : py install 3.12  ou https://www.python.org/downloads/
echo [ERROR] Python not found. Install Python 3.12: py install 3.12  or https://www.python.org/downloads/
pause
exit /b 1

:fail
echo.
echo [ERREUR / ERROR] La construction a echoue. / The build failed.
pause
exit /b 1
