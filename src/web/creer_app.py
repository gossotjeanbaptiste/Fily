import atexit
import shutil
import tempfile
from pathlib import Path

from flask import Flask

import fily
import langue
import parametres

import web
from web import routes


def creer_app():
    app = Flask(__name__, static_folder=None, template_folder=str(fily.WEB / "templates"))
    app.request_class = web._Requete   # gros envois écrits une seule fois
    app.json.sort_keys = False  # familles dans l'ordre images, audio, vidéo, données
    app.config["MAX_CONTENT_LENGTH"] = parametres.limite()   # 8 Go par fichier, ou rien si désactivée (Paramètres)
    app.register_error_handler(413, routes.trop_gros)
    app.register_error_handler(500, routes.erreur_interne)
    web._nettoyer_anciens(tempfile.gettempdir())   # restes d'un Fily fermé brutalement
    web.TRAVAIL = Path(tempfile.mkdtemp(prefix="fily-"))
    web.VERROU = open(web.TRAVAIL / ".verrou", "w")
    atexit.register(shutil.rmtree, web.TRAVAIL, ignore_errors=True)
    atexit.register(web.VERROU.close)   # atexit dans l'ordre inverse : fermé avant l'effacement
    atexit.register(web._arreter_travaux)   # et avant tout : un programme encore lancé tiendrait ses fichiers ouverts
    app.before_request(web._local_seulement)
    app.after_request(langue.reponse)
    for regle, vue, methodes in (
        ("/", routes.accueil, ["GET"]),
        ("/static/<path:nom>", routes.fichier_statique, ["GET"]),
        ("/api/info", routes.info, ["GET"]),
        ("/api/detect", routes.detecter, ["POST"]),
        ("/api/convert", routes.convertir, ["POST"]),
        ("/api/lien/infos", routes.lien_infos, ["POST"]),
        ("/api/lien/telecharger", routes.lien_telecharger, ["POST"]),
        ("/api/jobs", routes.taches, ["GET"]),
        ("/api/recevoir", routes.recevoir, ["POST"]),
        ("/api/job/<jid>", routes.tache, ["GET"]),
        ("/api/job/<jid>", routes.supprimer_tache, ["DELETE"]),
        ("/api/download/<jid>", routes.telecharger, ["GET"]),
        ("/api/apercu/<jid>/<vue>", routes.apercu, ["GET"]),
        ("/api/zip", routes.archive, ["POST"]),
        ("/api/quit", routes.quitter, ["POST"]),
        ("/api/mise-a-jour", routes.mise_a_jour_route, ["GET", "POST"]),
        ("/api/montrer", routes.montrer, ["POST"]),
        ("/api/parametres", routes.parametres_route, ["GET", "POST"]),
        ("/api/encodeurs", routes.encodeurs, ["GET"]),
        ("/api/file", routes.file_attente, ["GET", "POST"]),
        ("/api/pdf/ajouter", routes.pdf_ajouter, ["POST"]),
        ("/api/pdf/vignette/<jid>/<int:rang>", routes.pdf_vignette, ["GET"]),
        ("/api/pdf/creer", routes.pdf_creer, ["POST"]),
        ("/api/signature", routes.signature_gardee, ["GET", "POST", "DELETE"]),
        ("/api/signature/photo", routes.signature_photo, ["POST"]),
        ("/api/filigrane/ajouter", routes.filigrane_ajouter, ["POST"]),
        ("/api/filigrane/apercu", routes.filigrane_apercu, ["POST"]),
        ("/api/filigrane/creer", routes.filigrane_creer, ["POST"]),
        ("/api/retoucher/ajouter", routes.retoucher_ajouter, ["POST"]),
        ("/api/retoucher/vue/<jid>", routes.retoucher_vue, ["GET"]),
        ("/api/retoucher/creer", routes.retoucher_creer, ["POST"]),
        ("/api/couper/ajouter", routes.couper_ajouter, ["POST"]),
        ("/api/couper/image/<jid>/<float:instant>", routes.couper_image, ["GET"]),
        ("/api/couper/lancer", routes.couper_lancer, ["POST"]),
        ("/api/couper/assembler", routes.couper_assembler, ["POST"]),
        ("/api/infos/ajouter", routes.infos_ajouter, ["POST"]),
        ("/api/infos/retirer", routes.infos_retirer, ["POST"]),
        ("/api/texte/langues", routes.texte_langues, ["GET"]),
        ("/api/texte/lire", routes.texte_lire, ["POST"]),
        ("/api/texte/lu/<jid>", routes.texte_lu, ["GET"]),
        ("/api/texte/creer", routes.texte_creer, ["POST"]),
        ("/api/sous-titres/ecouter", routes.sous_titres_ecouter, ["POST"]),
        ("/api/sous-titres/lus/<jid>", routes.sous_titres_lus, ["GET"]),
        ("/api/sous-titres/apercu", routes.sous_titres_apercu, ["POST"]),
        ("/api/sous-titres/creer", routes.sous_titres_creer, ["POST"]),
        ("/licences/", routes.licences, ["GET"]),
        ("/licences/<path:nom>", routes.licences, ["GET"]),
    ):
        app.add_url_rule(regle, view_func=vue, methods=methodes)
    return app
