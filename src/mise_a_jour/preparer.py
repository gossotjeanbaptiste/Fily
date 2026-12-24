import json
import shutil

import mise_a_jour


def preparer(info):
    """Télécharge le .msi, vérifie son empreinte et le note prêt (mise_a_jour.pret). Lève une erreur sinon."""
    dossier = mise_a_jour.NOTE.parent
    shutil.rmtree(dossier, ignore_errors=True)   # rien ne s'accumule
    dossier.mkdir(parents=True, exist_ok=True)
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
    # écrite en dernier : un téléchargement coupé en route n'est jamais pris pour une mise à jour prête
    mise_a_jour.NOTE.write_text(json.dumps({"version": info["version"], "nom": info["nom"], "sha256": attendue}), encoding="utf-8")
