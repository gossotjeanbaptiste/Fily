"""Lance Fily : serveur sur 127.0.0.1 puis ouverture du navigateur. Déjà lancé ? Ouvre simplement l'onglet."""
import socket
import sys
import threading
import webbrowser
from pathlib import Path

if __package__ in (None, ""):  # exécutable PyInstaller ou « python fily/__main__.py »
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fily.app import create_app  # noqa: E402

PORT = 47815
URL = f"http://127.0.0.1:{PORT}/"


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:  # une instance tourne déjà
            webbrowser.open(URL)
            return
    if sys.stdout is None:  # exécutable sans console : Flask/werkzeug écrivent sur stdout
        import os
        sys.stdout = sys.stderr = open(os.devnull, "w")
    threading.Timer(0.8, webbrowser.open, [URL]).start()
    create_app().run(host="127.0.0.1", port=PORT, threaded=True)


if __name__ == "__main__":
    main()
