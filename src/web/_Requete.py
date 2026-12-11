import io
import tempfile
from pathlib import Path

from flask import Request

import web

SEUIL = 1 << 20   # en dessous (aperçus de détection, réglages), l'envoi reste en mémoire


class _Requete(Request):
    """Écrit tout gros fichier envoyé directement dans le dossier de travail de Fily : web._poser le déplace ensuite
    au lieu de le recopier (une vidéo de 8 Go n'occupe plus 16 Go, et la conversion démarre aussitôt).
    Ce qui n'a pas été déplacé est effacé à la fin de la requête."""

    def _get_file_stream(self, total_content_length, content_type, filename=None, content_length=None):
        if total_content_length is not None and total_content_length <= SEUIL:
            return io.BytesIO()
        flux = tempfile.NamedTemporaryFile(dir=web.TRAVAIL, prefix="envoi-", delete=False)
        self.__dict__.setdefault("_envois", []).append(flux)
        return flux

    def close(self):
        super().close()
        for flux in self.__dict__.get("_envois", []):   # envoi coupé en route : son fichier est encore ouvert ici
            try:
                flux.close()
                Path(flux.name).unlink(missing_ok=True)
            except OSError:
                pass
