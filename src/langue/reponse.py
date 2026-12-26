import json

import langue


def reponse(r):
    """Après chaque réponse de Fily (after_request) : ses messages passent dans la langue choisie. Seules des clés précises changent :
    un nom de fichier ou un texte à corriger appartient à l'utilisateur, comme un fichier envoyé (direct_passthrough), même en JSON."""
    if r.direct_passthrough or not r.is_json or langue.courante() == "fr":
        return r

    def traduire(cle, v):
        if isinstance(v, dict):
            return {c: traduire(cle if cle == "notes" else c, w) for c, w in v.items()}
        if isinstance(v, list):
            return [traduire(cle, w) for w in v]
        if cle == "nom":   # sorte d'info cachée ou favori fourni avec Fily ; celui de l'utilisateur n'est pas au catalogue
            return langue._catalogue("messages").get(v, v)
        return langue.message(v) if cle in ("error", "remarque", "notes", "refus_alleger") and isinstance(v, str) else v

    r.set_data(json.dumps(traduire("", r.get_json()), ensure_ascii=False))
    return r
