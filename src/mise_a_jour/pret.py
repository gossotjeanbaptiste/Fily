import json

import mise_a_jour


def pret():
    """(version, .msi) de la mise à jour déjà téléchargée, plus récente que Fily et à l'empreinte juste, ou None."""
    try:
        note = json.loads(mise_a_jour.NOTE.read_text(encoding="utf-8"))
        msi = mise_a_jour.NOTE.parent / note["nom"]
        if mise_a_jour.plus_recente(note["version"]) and mise_a_jour.empreinte(msi) == note["sha256"]:
            return note["version"], msi
    except (OSError, ValueError, KeyError, TypeError):   # rien de téléchargé, ou note abîmée
        pass
    return None
