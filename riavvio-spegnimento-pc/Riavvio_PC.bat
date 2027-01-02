@echo off
title Riavvio PC - conto alla rovescia
rem Apre l'app moderna gia' in modalita' Riavvia.
rem Nessuna azione senza conferma: nell'app premi "Conferma" e puoi
rem annullare durante il conto alla rovescia (Esc).
rem Non servono privilegi di amministratore.

set "APP=%~dp0Riavvio_Spegnimento_PC.pyw"

where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw "%APP%" --riavvia
    exit /b
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "%APP%" --riavvia
    exit /b
)

echo.
echo   Python non trovato sul PC.
echo   Installa Python da https://www.python.org/downloads/
echo   spuntando "Add python.exe to PATH", poi riprova.
echo.
echo   Il PC NON e' stato riavviato.
echo.
pause
