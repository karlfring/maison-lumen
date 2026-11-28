@echo off
setlocal
cd /d "%~dp0.."
rem ==========================================================================
rem  Suppression des données en fin de mission.
rem  Supprime : les exports bruts (data\raw), les données publiques
rem  téléchargées (data\external), la base DuckDB, les dossiers target et
rem  logs, les journaux d'exécution et les exports Power BI (exports).
rem  Le code (modèles dbt, scripts) est conservé : il ne contient aucune donnée.
rem ==========================================================================
echo.
echo ATTENTION : toutes les donnees du projet vont etre supprimees definitivement.
echo Dossier : %CD%
echo.
set /p CONFIRM=Tapez SUPPRIMER pour confirmer : 
if /i not "%CONFIRM%"=="SUPPRIMER" (echo Annule. & goto :end)

set "REPORT=%CD%\attestation_suppression_%date:~6,4%%date:~3,2%%date:~0,2%.txt"
echo Rapport de suppression des donnees > "%REPORT%"
echo Date : %date% %time% >> "%REPORT%"
echo Dossier : %CD% >> "%REPORT%"
echo. >> "%REPORT%"
echo Fichiers supprimes : >> "%REPORT%"
for %%D in ("data\raw" "data\external" "exports") do (
  if exist %%D (dir /b /s /a-d %%D >> "%REPORT%" 2>nul & del /f /q /s %%D\*.* >nul 2>&1)
)
for %%F in (maison_lumen.duckdb maison_lumen.duckdb.wal install_log.txt build_log.txt) do (
  if exist "%%F" (echo %CD%\%%F >> "%REPORT%" & del /f /q "%%F")
)
for %%D in (target logs) do (
  if exist "%%D" (echo %CD%\%%D\ >> "%REPORT%" & rmdir /s /q "%%D")
)
echo. >> "%REPORT%"
echo Penser aussi a supprimer : l'archive recue, les pieces jointes, >> "%REPORT%"
echo la corbeille et toute copie sur cle USB ou disque externe. >> "%REPORT%"
echo Termine. Rapport : %REPORT%

:end
pause
endlocal
