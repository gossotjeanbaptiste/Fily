import ctypes
import json
import sys
import time
import urllib.error
import urllib.request

import fily


def rappeler():
    """Demande au Fily déjà lancé de montrer sa fenêtre. False s'il est dans le navigateur ou ne répond pas."""
    if sys.platform == "win32":
        ctypes.windll.user32.AllowSetForegroundWindow(-1)   # sinon Windows ferait seulement clignoter l'autre Fily
    demande = urllib.request.Request(fily.URL + "api/montrer", data=b"", method="POST")
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # jamais par le proxy de Windows
    for _ in range(20):   # l'autre Fily démarre peut-être encore (double-clic répété)
        try:
            with direct.open(demande, timeout=20) as r:
                return json.load(r)["ok"]
        except urllib.error.HTTPError:
            return False
        except OSError:
            time.sleep(0.25)
    return False
