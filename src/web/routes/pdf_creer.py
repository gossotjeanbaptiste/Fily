import re
import threading
import time
import uuid

from flask import jsonify, request

import web
from web import routes


def pdf_creer():
    """Lance l'assemblage : {pages: [{id, page, tour, signature}], nom, separes, mot_de_passe}. id : fichier reçu par
    /api/pdf/ajouter ; page : son rang, depuis 0 ; tour : 0, 90, 180 ou 270 degrés ;
    signature : null, ou {image, x, y, l, h, tour} (pdf._poser_signature)."""
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    demande, nom, separes, mot_de_passe = d.get("pages"), d.get("nom", ""), d.get("separes", False), d.get("mot_de_passe") or None
    if not (isinstance(demande, list) and isinstance(nom, str) and type(separes) is bool and isinstance(mot_de_passe, str | None)):
        return jsonify(error="Demande illisible."), 400
    if not demande:
        return jsonify(error="Il ne reste aucune page."), 400
    if mot_de_passe and len(mot_de_passe.encode()) > 127:   # au-delà, la norme PDF le coupe sans le dire
        return jsonify(error="Mot de passe trop long : 127 caractères au plus."), 400
    pages, recus = [], {}
    for p in demande:
        jid, rang, tour = (p.get(c) for c in ("id", "page", "tour")) if isinstance(p, dict) else (None, None, None)
        recu = web.TACHES.get(jid) if isinstance(jid, str) else None
        if not recu or recu["status"] != "recu" or recu["page"] != "pdf":
            return jsonify(error="Un des fichiers n'est plus là : déposez-le à nouveau."), 409
        if type(rang) is not int or not 0 <= rang < recu["pages"] or type(tour) is not int or tour not in (0, 90, 180, 270):
            return jsonify(error="Demande illisible."), 400
        recus[jid] = recu
        signature = p.get("signature")
        if signature is not None:
            if not routes._signature_valide(signature):
                return jsonify(error="Signature illisible : dessinez-la à nouveau."), 400
            signature = {c: signature[c] for c in ("image", "x", "y", "l", "h", "tour")}
        pages.append((jid, rang, tour, signature))
    nouveau = uuid.uuid4().hex
    dossier = web.TRAVAIL / nouveau
    sources = dossier / "sources"
    sources.mkdir(parents=True)
    for jid, recu in recus.items():   # sous un second nom : retirer un fichier de la page n'arrête pas la création
        web._relier(recu["out"], sources / f"{jid}.pdf")
    nom = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", nom).strip(" .")[:150] or "document"
    cible = "zip" if separes and len(pages) > 1 else "pdf"
    tache = {"status": "working", "progress": None, "name": f"{nom}.{cible}", "page": "pdf", "source": f"{nom}.pdf",
             "taille": sum(r["taille"] for r in recus.values()), "cible": cible, "debut": time.time(),
             "reglages": {"sources": {jid: sources / f"{jid}.pdf" for jid in recus}, "pages": pages, "separes": separes,
                          "mot_de_passe": mot_de_passe}}
    web.TACHES[nouveau] = tache
    threading.Thread(target=routes._executer, args=(tache, sources, cible, dossier), daemon=True).start()
    return jsonify(id=nouveau)
