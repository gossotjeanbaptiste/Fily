import os
import subprocess
import sys
import time

import fily
import langue
import web
from conversion import media

# Notification de Windows (WinRT, sans bibliothèque) ; textes passés par l'environnement, échappés pour le XML.
# L'identifiant « Fily » est déclaré dans HKCU pour que la notification porte le nom de Fily.
SCRIPT = r"""
$k = 'HKCU:\Software\Classes\AppUserModelId\Fily'
if (!(Test-Path $k)) { New-Item $k -Force | Out-Null }
Set-ItemProperty $k DisplayName 'Fily'
Set-ItemProperty $k IconUri $env:FILY_ICONE
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType = WindowsRuntime] | Out-Null
$e = { param($t) [Security.SecurityElement]::Escape($t) }
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml("<toast activationType='protocol' launch='$(& $e $env:FILY_URL)'><visual><binding template='ToastGeneric'><text>$(& $e $env:FILY_TITRE)</text><text>$(& $e $env:FILY_NOM)</text></binding></visual></toast>")
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Fily').Show([Windows.UI.Notifications.ToastNotification]::new($x))
"""


def _prevenir_fin(tache):
    """Travail long (plus de 30 s) fini alors qu'aucun onglet de Fily ne le suit (fermé, ou caché depuis plus
    d'une minute et demie) : notification de Windows, qui rouvre Fily au clic. L'onglet ouvert prévient lui-même."""
    if tache.get("abandon"):   # retiré de la liste, ou Fily qu'on ferme : ni fini ni en échec
        return
    maintenant = time.time()
    if sys.platform != "win32" or maintenant - tache.get("debut", maintenant) < 30 or maintenant - web.VU < 90:
        return
    titre = {"done": "Fily : conversion terminée", "error": "Fily : la conversion a échoué"}.get(tache["status"])
    if tache.get("page") == "lien":
        titre = {"done": "Fily : vidéo récupérée", "error": "Fily : le téléchargement a échoué"}.get(tache["status"])
    env = {**os.environ, "FILY_TITRE": langue.message(titre or "Fily"), "FILY_NOM": tache["name"], "FILY_URL": fily.URL,
           "FILY_ICONE": str(fily.WEB / "static" / "img" / "favicon.ico")}
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-Command", SCRIPT], env=env,
                         creationflags=media.SANS_FENETRE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass   # pas de notification : le fichier reste prêt dans Fily
