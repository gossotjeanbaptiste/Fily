from pathlib import Path

from flask import jsonify, request

import web
from conversion import retouche
from web import routes


def _dedans(boite, largeur, hauteur):
    """Vrai si boite est un rectangle [x, y, largeur, hauteur], en pixels entiers, contenu dans l'image."""
    return (isinstance(boite, list) and len(boite) == 4 and all(type(v) is int for v in boite) and min(boite[:2]) >= 0 and min(boite[2:]) >= 1
            and boite[0] + boite[2] <= largeur and boite[1] + boite[3] <= hauteur)


def retoucher_creer():
    """Crée la copie : {id, tours, miroir, cadre, zones, flou, largeur, format}. tours : quarts de tour à droite, après le
    miroir ; cadre et zones : [x, y, largeur, hauteur] en pixels sur l'image déjà tournée ; largeur : celle de la copie."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    recu = web.TACHES.get(d.get("id")) if isinstance(d.get("id"), str) else None
    if not recu or recu["status"] != "recu" or recu["page"] != "retoucher":
        return jsonify(error="Le fichier n'est plus là : déposez-le à nouveau."), 409
    tours, miroir, cadre, zones, flou, largeur, cible = (d.get(c) for c in ("tours", "miroir", "cadre", "zones", "flou", "largeur", "format"))
    if (type(tours) is not int or tours not in range(4) or type(miroir) is not bool or type(flou) is not bool or type(largeur) is not int
            or not isinstance(cible, str) or cible not in retouche.SORTIES or not isinstance(zones, list)):
        return jsonify(error="Demande illisible."), 400
    vue = recu["pixels"][::-1] if tours % 2 else recu["pixels"]
    if not all(_dedans(b, *vue) for b in (cadre, *zones)):
        return jsonify(error="Demande illisible."), 400
    if largeur < 1 or largeur * max(1, cadre[3] * largeur / cadre[2]) > retouche.PIXELS_MAX:
        return jsonify(error="Largeur impossible : l'image aurait plus de 300 millions de pixels, ou aucun."), 400
    return routes._lancer_tache(recu, "retoucher", f"{Path(recu['name']).stem}-retouche.{cible}", cible,
                                tours=tours, miroir=miroir, cadre=cadre, zones=zones, flou=flou, largeur=largeur, cible=cible)
