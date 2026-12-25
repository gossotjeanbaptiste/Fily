import ipaddress
from urllib.parse import urlparse


def valider_lien(url):
    """Message d'erreur si le lien n'est pas une page web publique (http ou https), sinon None."""
    try:
        p = urlparse(url)
    except ValueError:   # « http://[abc »
        p = None
    if not p or p.scheme not in ("http", "https") or not p.hostname:
        return "Lien invalide : collez une adresse qui commence par https://"
    hote = p.hostname
    # shortcut: un nom qui pointe vers une adresse privée passe ; résoudre le DNS si Fily sort un jour de 127.0.0.1
    try:
        local = not ipaddress.ip_address(hote).is_global
    except ValueError:
        local = hote == "localhost" or hote.endswith((".localhost", ".local"))
    return "Ce lien pointe vers votre ordinateur ou votre réseau local." if local else None
