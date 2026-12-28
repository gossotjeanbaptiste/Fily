from pathlib import Path

import conversion
import formats
from conversion import archives, bureautique, courriels, documents, donnees, images, impression, media, modeles3d, pdf, sous_titres, unreal


def convertir(source, cible, dossier, progression=lambda fraction: None, signaler=lambda champs: None, **reglages):
    """Convertit source vers l'extension cible dans dossier ; renvoie le chemin produit.
    progression(f) reçoit l'avancement entre 0 et 1 (audio, vidéo, pages d'un PDF, G-code ; le reste est quasi instantané),
    ou None pendant un travail sans pourcentage (Unreal, LibreOffice).
    signaler(champs) reçoit les champs d'un fichier de données qui ne tiennent pas dans un tableau.
    reglages : jeu et usmap pour un asset Unreal, dont la sortie (cible « auto ») dépend du contenu ;
    pistes pour une vidéo (pistes vidéo, audio et sous-titres choisies, voir media._carte) ;
    fond pour enlever le fond d'une image, qui peut alors garder son format (PNG vers PNG)."""
    source, cible = Path(source), cible.lower()
    ext = formats.extension(source.name)
    fond = bool(reglages.get("fond")) and formats.famille(ext) == "image" and cible in formats.SORTIES["image"]
    if cible == formats.SYNONYMES.get(ext, ext) and not fond:  # extension corrigée : le fichier porte déjà la bonne, rien à convertir
        return source
    if cible not in formats.cibles(ext) and not fond:
        raise conversion.ErreurConversion(f"Conversion {ext.upper() or '?'} vers {cible.upper()} non prise en charge.")
    sortie = Path(dossier) / f"{source.stem}{'-sans-fond' if fond else ''}.{cible}"
    fam = formats.famille(ext)
    if fam == "unreal":
        sortie = unreal.convertir_unreal(source, dossier, progression, **reglages)
    elif fam in ("audio", "video"):
        media.convertir_media(source, sortie, cible, progression, reglages.get("pistes"))
    elif fam == "modele3d":
        modeles3d.convertir_modele3d(source, sortie, cible)
    elif fam == "impression":
        impression.convertir_bgcode(source, sortie, cible, progression)
    elif fam == "archive":
        archives.convertir_archive(source, sortie, cible, progression)
    elif fam == "soustitres":
        sous_titres.convertir_sous_titres(source, sortie, progression)
    # un Word passe aussi par LibreOffice pour garder sa mise en page en PDF ; sans lui, convertir_document en garde le texte
    elif (fam == "bureautique" or cible in formats.PAR_LIBREOFFICE.get(ext, [])
          or (ext, cible) == ("docx", "pdf") and bureautique.soffice_exe()):
        sortie = bureautique.convertir_bureautique(source, sortie, cible, progression)
    elif fam == "pdf":
        sortie = pdf.convertir_pdf(source, sortie, cible, progression)
    elif fam == "image":
        images.convertir_image(source, sortie, cible, fond, progression)
    elif fam == "email":
        courriels.convertir_courriel(source, sortie, cible)
    elif fam == "document":
        documents.convertir_document(source, sortie, cible)
    else:
        donnees.convertir_donnees(source, sortie, cible, signaler)
    if not sortie.exists() or sortie.stat().st_size == 0:
        raise conversion.ErreurConversion("La conversion n'a produit aucun fichier.")
    return sortie
