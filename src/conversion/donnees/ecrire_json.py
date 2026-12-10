import json


def ecrire_json(lignes, sortie):
    sortie.write_text(json.dumps(lignes, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
