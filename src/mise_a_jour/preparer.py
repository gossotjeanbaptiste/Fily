from pathlib import Path
import mise_a_jour


def preparer(info, dossier=None):
    """Télécharge le .msi et vérifie son empreinte. Renvoie son chemin, ou lève une erreur."""
    dossier = Path(dossier or mise_a_jour.dossier_telechargement())
    msi = dossier / info["nom"]
    req = mise_a_jour.urllib.request.Request(info["sha256"], headers={"User-Agent": mise_a_jour.ENTETES["User-Agent"]})
    with mise_a_jour.urllib.request.urlopen(req, timeout=30) as r:
        attendue = mise_a_jour.empreinte_attendue(r.read().decode("utf-8", errors="replace"))
    if not attendue:
        raise ValueError("empreinte SHA-256 illisible")
    mise_a_jour._telecharger(info["msi"], msi)
    if mise_a_jour.empreinte(msi) != attendue:
        msi.unlink(missing_ok=True)
        raise ValueError("empreinte SHA-256 différente : fichier corrompu ou modifié, installation annulée")
    return msi
