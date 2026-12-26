import contextlib
import io
import itertools
import zipfile

import conversion
from conversion import pdf


def assembler_pdf(dossier, progression, sources, pages, separes=False, mot_de_passe=None):
    """Nouveau PDF fait des pages choisies : [(clé de sources, rang de la page, rotation en degrés, signature)], dans
    cet ordre ; signature : les réglages de pdf._poser_signature, ou None.
    separes : un PDF par page, dans un .zip dès la deuxième. Renvoie le chemin produit."""
    from pypdf import PdfReader, PdfWriter

    def ecrire(choisies, sortie):
        with PdfWriter() as neuf:
            # append et non add_page : lui seul laisse dehors les pages retirées qu'un lien ou un formulaire désigne encore
            for cle, suite in itertools.groupby(choisies, key=lambda p: p[0]):
                if not separes:
                    progression(len(neuf.pages) / len(pages))
                neuf.append(lus[cle], pages=[rang for _, rang, *_ in suite])
            for page, (_, _, tour, signature) in zip(neuf.pages, choisies, strict=True):
                if signature:
                    pdf._poser_signature(page, **signature)
                if tour:
                    page.rotate(tour)
            if mot_de_passe:
                neuf.encrypt(mot_de_passe, algorithm="AES-256")
            neuf.write(sortie)

    try:
        with contextlib.ExitStack() as ouverts:
            lus = {cle: ouverts.enter_context(PdfReader(str(chemin))) for cle, chemin in sources.items()}
            if not separes or len(pages) == 1:
                sortie = dossier / "resultat.pdf"
                ecrire(pages, str(sortie))
                return sortie
            sortie = dossier / "resultat.zip"
            with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
                for i, page in enumerate(pages):
                    progression(i / len(pages))
                    seule = io.BytesIO()   # pypdf relit ce qu'il écrit : impossible directement dans le .zip
                    ecrire([page], seule)
                    z.writestr(f"page-{i + 1:0{max(3, len(str(len(pages))))}}.pdf", seule.getvalue())
            return sortie
    except (conversion.ErreurConversion, MemoryError, OSError):
        raise
    except Exception as e:   # pypdf lève de tout sur un PDF bancal
        raise conversion.ErreurConversion("Un des PDF est abîmé : Fily ne peut pas réécrire ses pages.") from e
