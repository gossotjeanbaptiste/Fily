import formats
from conversion import courriels, documents


def convertir_courriel(source, sortie, cible):
    """E-mail .eml ou .msg -> page HTML (qui n'exécute ni ne charge rien), PDF ou texte brut."""
    lire = courriels._lire_msg if formats.extension(source.name) == "msg" else courriels._lire_eml
    fragment, titre = courriels._en_fragment(lire(source))
    if cible == "html":
        documents.ecrire_html(fragment, titre, sortie, protege=True)
    else:
        {"pdf": documents.ecrire_pdf, "txt": documents.ecrire_texte}[cible](fragment, titre, sortie)
