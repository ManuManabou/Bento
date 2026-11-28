@echo off
rem Links the addon folder into Anki. Restart Anki afterwards.
mklink /J "%APPDATA%\Anki2\addons21\bento_helper" "%~dp0addon"
