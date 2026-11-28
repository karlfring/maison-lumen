@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "LOG=%~dp0build_log.txt"
echo ===== dbt build %date% %time% ===== > "%LOG%"
".venv\Scripts\dbt.exe" build --no-use-colors >> "%LOG%" 2>&1
if errorlevel 1 (echo DBT_BUILD_FAILED >> "%LOG%") else (echo DBT_BUILD_OK >> "%LOG%")
echo FIN >> "%LOG%"
endlocal
