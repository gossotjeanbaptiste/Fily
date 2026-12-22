@echo off
rem Lance l'interface web de Fily depuis le code (accessible uniquement depuis ce PC).
rem Double-clique sur ce fichier : le navigateur s'ouvre sur http://127.0.0.1:47815
rem Pour arreter : bouton "Quitter" dans l'interface (ou ferme cette fenetre).
cd /d "%~dp0.."
if not exist outils\yt-dlp.exe python installeur\recuperer_yt_dlp.py
if not exist outils\deno.exe python installeur\recuperer_yt_dlp.py
if not exist build\fily-unreal\fily-unreal.exe dotnet publish outils-unreal -c Release -o build\fily-unreal
python fily.py
rem La fenetre reste ouverte seulement en cas d'erreur, pour pouvoir la lire.
if errorlevel 1 pause
