@echo off
setlocal
cd /d "%~dp0"
set "LOG=%~dp0install_log.txt"
set PYTHONUTF8=1
echo ===== Installation Maison Lumen %date% %time% ===== > "%LOG%"

rem dbt-core 1.x fonctionne avec Python 3.10 a 3.14 : on utilise Python 3.13,
rem installe a cote de la version principale du PC.

rem --- 1. Python 3.13 deja present ?
py -3.13 --version >> "%LOG%" 2>&1 && (set "PY=py -3.13" & goto :havepy)
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (set "PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe"" & goto :havepy)

rem --- 2. Installation via le gestionnaire Python (python.org)
echo Installation de Python 3.13 via py install >> "%LOG%"
py install 3.13 --yes < nul >> "%LOG%" 2>&1
py -3.13 --version >> "%LOG%" 2>&1 && (set "PY=py -3.13" & goto :havepy)

rem --- 3. Sinon, via winget (installation utilisateur, sans droits admin)
echo Installation de Python 3.13 via winget >> "%LOG%"
winget install -e --id Python.Python.3.13 --scope user --accept-package-agreements --accept-source-agreements --disable-interactivity >> "%LOG%" 2>&1
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" (set "PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe"" & goto :havepy)
py -3.13 --version >> "%LOG%" 2>&1 && (set "PY=py -3.13" & goto :havepy)
echo PYTHON313_MISSING >> "%LOG%"
goto :end

:havepy
echo Python utilise : %PY% >> "%LOG%"
%PY% --version >> "%LOG%" 2>&1

rem --- 4. Environnement virtuel du projet (--clear le recree s'il existait deja)
%PY% -m venv --clear .venv >> "%LOG%" 2>&1
if not exist ".venv\Scripts\python.exe" (echo VENV_FAILED >> "%LOG%" & goto :end)
".venv\Scripts\python.exe" --version >> "%LOG%" 2>&1

rem --- 5. Installation de dbt + DuckDB
".venv\Scripts\python.exe" -m pip install --upgrade pip >> "%LOG%" 2>&1
".venv\Scripts\python.exe" -m pip install "dbt-core>=1.9,<2" dbt-duckdb pandas numpy >> "%LOG%" 2>&1
if errorlevel 1 (echo PIP_FAILED >> "%LOG%" & goto :end)
".venv\Scripts\dbt.exe" --version >> "%LOG%" 2>&1

rem --- 6. Construction et tests du projet
".venv\Scripts\dbt.exe" build --no-use-colors >> "%LOG%" 2>&1
if errorlevel 1 (echo DBT_BUILD_FAILED >> "%LOG%") else (echo DBT_BUILD_OK >> "%LOG%")

:end
echo FIN >> "%LOG%"
endlocal
