import json
import re

import detection
import formats

MARKDOWN = re.compile(r"^(#{1,6} \S|\s{0,3}[-*+] \S|\s{0,3}\d+\. \S|```|> |\|.*\|\s*$)|\*\*\S|\]\(", re.M)

SRT = re.compile(r"\s*\d+[ \t]*\r?\n\d+:\d\d:\d\d[,.]\d+ --> ")   # « 1 », puis « 00:00:01,000 --> 00:00:02,000 »

DEBUT_JSON = re.compile(r'[\ufeff\s\[]*\{\s*["}]')   # « [{"nom" » : ni un journal « [12:00] », ni un texte entre crochets


def _texte(debut, nom, tronque=False):
    """Format d'un fichier texte : html, svg, xml, eml, srt, vtt, ass, json, yaml, toml, csv, tsv, md ou txt (None si ce n'est pas du texte).
    Le texte n'a pas de signature : la forme décide, l'extension ne fait que départager CSV, Markdown, YAML, TOML et texte brut."""
    texte = detection._decoder_texte(debut, tronque)
    if texte is None or not texte.strip():
        return None
    declare = formats.SYNONYMES.get(formats.extension(nom), formats.extension(nom))
    debut_texte = texte.lstrip().lstrip("\ufeff")[:200].lower()
    if debut_texte.startswith(("<!doctype html", "<html")) or (declare == "html" and debut_texte.startswith("<")):
        return "html"   # page HTML : elle s'annonce, ou commence par une balise et se dit .html
    if debut_texte.startswith("<") and "<svg" in texte[:4096].lower():
        return "svg"   # dessin vectoriel : du XML dont la racine est <svg>
    if debut_texte.startswith("<?xml") or declare == "xml" and debut_texte.startswith("<"):
        return "html" if "<html" in texte[:4096].lower() else "xml"   # XHTML : une page HTML
    if debut_texte.startswith("webvtt"):
        return "vtt"
    if debut_texte.startswith("[script info]"):
        return "ssa" if declare == "ssa" else "ass"
    if SRT.match(texte.lstrip("\ufeff")):
        return "srt"
    if detection._ressemble_eml(texte):
        return "eml"
    if (debut_texte.startswith("solid") and "facet" in texte[:4096].lower()):
        return "stl"   # STL texte
    if detection._ressemble_obj(texte):
        return "obj"
    if declare == "md":
        return "md"
    if declare == "csv" and texte.lstrip()[:1] not in "{[":  # CSV d'une seule colonne : rien ne le distingue du texte
        return "csv"
    if texte.lstrip()[:1] in "{[":
        try:
            json.loads(texte)
            return "json"
        except (ValueError, RecursionError):   # RecursionError : des milliers de crochets ouverts
            if declare == "json" or tronque and DEBUT_JSON.match(texte):  # JSON coupé par l'échantillon
                return "json"
    if declare in ("yaml", "toml"):   # rien ne les distingue sûrement d'un texte : une erreur s'affiche s'ils sont mal écrits
        return declare
    if declare != "txt" and detection._ressemble_csv(texte):
        premiere = texte.lstrip("\ufeff").split("\n", 1)[0]
        tabulations = "\t" in premiere and not any(c in premiere for c in ",;|")
        return "tsv" if tabulations and declare != "csv" else "csv"   # un « .csv » à tabulations reste un CSV
    if declare != "txt" and len(MARKDOWN.findall(texte)) >= 2:
        return "md"
    return "txt"

