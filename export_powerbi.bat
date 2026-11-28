@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "LOG=%~dp0export_log.txt"
echo ===== Export Power BI %date% %time% ===== > "%LOG%"
".venv\Scripts\python.exe" scripts\export_powerbi.py >> "%LOG%" 2>&1
echo FIN >> "%LOG%"
endlocal
