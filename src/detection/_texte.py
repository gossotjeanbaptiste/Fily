import json
import re

import detection
import formats

MARKDOWN = re.compile(r"^(#{1,6} \S|\s{0,3}[-*+] \S|\s{0,3}\d+\. \S|```|> |\|.*\|\s*$)|\*\*\S|\]\(", re.M)


def _texte(debut, nom, tronque=False):
    """Format d'un fichier texte : json, csv, md ou txt (None si ce n'est pas du texte).
    Le texte n'a pas de signature : la forme décide, l'extension ne fait que départager CSV, Markdown et texte brut."""
    texte = detection._decoder_texte(debut, tronque)
    if texte is None or not texte.strip():
        return None
    declare = formats.SYNONYMES.get(formats.extension(nom), formats.extension(nom))
    if declare == "md":
        return "md"
    if declare == "csv" and texte.lstrip()[:1] not in "{[":  # CSV d'une seule colonne : rien ne le distingue du texte
        return "csv"
    if texte.lstrip()[:1] in "{[":
        try:
            json.loads(texte)
            return "json"
        except ValueError:
            if tronque or declare == "json":  # JSON coupé par l'échantillon
                return "json"
    if declare != "txt" and detection._ressemble_csv(texte):
        return "csv"
    if declare != "txt" and len(MARKDOWN.findall(texte)) >= 2:
        return "md"
    return "txt"

