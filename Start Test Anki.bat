@echo off
rem Separate test Anki: own folder, own add-ons, AnkiConnect on 8799. Runs next to your real Anki.
set USERNAME=ankitest
set USER=ankitest
set LOGNAME=ankitest
start "" "%LOCALAPPDATA%\Programs\Anki\Anki.exe" -b "%~dp0Test Anki"
