"""Toutes les conversions du catalogue : un petit fichier de chaque format d'entrée, converti vers chaque sortie autorisée.
Le résultat doit être reconnu à son contenu comme le format demandé, et garder l'essentiel (taille d'image, durée,
lignes d'un tableau). Comme chaque format de sortie est aussi testé en entrée, chaque paire l'est dans les deux sens.
Les fichiers audio et vidéo sont fabriqués par ffmpeg : cette suite prend une à deux minutes."""
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

import fichiers_essai
import pypdfium2
import pytest
from PIL import Image

import formats
from conversion import bureautique, convertir, media
from detection import detecter_fichier

FAMILLES = ("image", "audio", "video", "data", "document")
SANS_ECHANTILLON = {"cr2", "cr3", "nef", "arw",   # RAW d'appareils : impossibles à fabriquer (vraies photos : test_raw)
                    "yaml", "yml", "toml", "xml", "epub"}   # essayés à part (test_formats_en_plus)
ENTREES = {fam: sorted(e for e in formats.catalogue()[fam]["in"] if e not in SANS_ECHANTILLON) for fam in FAMILLES}
PAIRES = [(fam, e, c) for fam in FAMILLES for e in ENTREES[fam] for c in formats.cibles(e) if c not in formats.PAR_LIBREOFFICE.get(e, [])]
LIGNES = [{"ville": "Nancy", "habitants": "104000"}, {"ville": "Metz", "habitants": "118000"}, {"ville": "Épinal", "habitants": "32000"}]

# Fichiers audio et vidéo d'une seconde, écrits par ffmpeg (codec habituel de chaque format)
AUDIO = {"wav": [], "mp3": ["-c:a", "libmp3lame"], "flac": [], "ogg": ["-c:a", "libvorbis"], "opus": ["-c:a", "libopus"],
         "m4a": ["-c:a", "aac"], "aac": ["-c:a", "aac", "-f", "adts"], "wma": ["-c:a", "wmav2", "-f", "asf"]}
VIDEO = {"mp4": [], "m4v": ["-f", "mp4", "-brand", "M4V "], "mov": [], "mkv": [], "webm": [], "avi": [], "flv": ["-c:a", "libmp3lame", "-ar", "44100"],
         "wmv": ["-c:v", "wmv2", "-c:a", "wmav2"], "ogv": ["-c:v", "libtheora", "-c:a", "libvorbis"]}


def _ffmpeg(*args):
    subprocess.run([media.ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def _fabriquer(ext, dossier):
    """Petit fichier réel au format ext."""
    chemin = dossier / f"essai.{ext}"
    fam = formats.famille(ext)
    if fam == "image":
        img = Image.linear_gradient("L").resize((48, 32)).convert("RGB")
        if ext == "ico":   # une vraie icône est carrée
            img = img.resize((48, 48))
        if ext == "heic":
            import pillow_heif
            pillow_heif.from_pillow(img).save(chemin, quality=90)
        elif ext == "svg":
            chemin.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="32"><rect width="48" height="32" fill="#5b4fe0"/>'
                              '<circle cx="24" cy="16" r="10" fill="#fff"/></svg>', encoding="utf-8")
        elif ext == "psd":
            chemin.write_bytes(fichiers_essai.psd(img))
        elif ext == "jxl":
            import imagecodecs
            import numpy
            chemin.write_bytes(imagecodecs.jpegxl_encode(numpy.asarray(img)))
        elif ext == "dng":
            chemin.write_bytes(fichiers_essai.dng(48, 32))
        else:
            img.save(chemin, {"jpg": "JPEG", "tiff": "TIFF", "dds": "DDS"}.get(ext, ext.upper()))
    elif fam == "audio":
        _ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=1", *AUDIO[ext], chemin)
    elif fam == "video":
        _ffmpeg("-f", "lavfi", "-i", "testsrc=size=64x48:rate=10:duration=1", "-f", "lavfi", "-i", "sine=duration=1",
                "-pix_fmt", "yuv420p", "-shortest", *VIDEO[ext], chemin)
    elif ext == "csv":
        chemin.write_text("ville;habitants\n" + "\n".join(f"{l['ville']};{l['habitants']}" for l in LIGNES), encoding="utf-8")
    elif ext == "json":
        chemin.write_text(json.dumps(LIGNES, ensure_ascii=False), encoding="utf-8")
    elif ext == "tsv":
        chemin.write_text("ville\thabitants\n" + "\n".join(f"{l['ville']}\t{l['habitants']}" for l in LIGNES), encoding="utf-8")
    elif ext in ("xlsx", "xlsm"):
        from openpyxl import Workbook
        classeur = Workbook()
        classeur.active.append(["ville", "habitants"])
        for l in LIGNES:
            classeur.active.append([l["ville"], l["habitants"]])
        classeur.save(chemin)
        if ext == "xlsm":   # un classeur à macros : son projet VBA (vide ici) est ce qui le distingue
            with zipfile.ZipFile(chemin, "a") as z:
                z.writestr("xl/vbaProject.bin", b"\xd0\xcf\x11\xe0")
    elif ext == "xls":   # écrit une fois par xlwt (absent de Fily et de la CI)
        shutil.copyfile(Path(__file__).parent / "donnees" / "essai.xls", chemin)
    elif ext == "ods":
        chemin.write_bytes(fichiers_essai.ods([["ville", "habitants"]] + [[l["ville"], int(l["habitants"])] for l in LIGNES]))
    elif ext == "html":
        chemin.write_text("<!DOCTYPE html><html><head><title>Compte rendu</title><script>alert(1)</script></head><body>"
                          "<h1>Compte rendu</h1><p>Réunion du <strong>11 décembre</strong>.</p>"
                          "<ul><li>budget validé</li><li>nouvelle version</li></ul></body></html>", encoding="utf-8")
    elif ext == "docx":
        import docx
        doc = docx.Document()
        doc.add_heading("Compte rendu", 1)
        doc.add_paragraph("Réunion du ").add_run("11 décembre").bold = True
        for point in ("budget validé", "nouvelle version"):
            doc.add_paragraph(point, style="List Bullet")
        doc.save(chemin)
    elif ext == "md":
        chemin.write_text("# Compte rendu\n\nRéunion du **11 décembre**.\n\n- budget validé\n- nouvelle version\n", encoding="utf-8")
    else:
        chemin.write_text("Compte rendu\n\nRéunion du 11 décembre : budget validé.\n", encoding="utf-8")
    return chemin


@pytest.fixture(scope="module")
def echantillons(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("echantillons")
    chemins = {e: _fabriquer(e, dossier) for fam in FAMILLES for e in ENTREES[fam] if e not in formats.SYNONYMES}
    for autre, ext in formats.SYNONYMES.items():   # même fichier, autre extension : .jpeg, .tif, .htm…
        if ext in chemins:
            chemins[autre] = Path(shutil.copyfile(chemins[ext], dossier / f"essai.{autre}"))
    return chemins


def test_echantillons_reconnus(echantillons):
    """Les fichiers d'essai sont bien ceux qu'on croit (sinon le reste ne prouve rien)."""
    for ext, chemin in echantillons.items():
        assert detecter_fichier(chemin, chemin.name) == formats.SYNONYMES.get(ext, ext), ext


def _lignes(chemin):
    """Lignes d'un tableau converti, relues en repassant par JSON."""
    if chemin.suffix != ".json":
        chemin = convertir(chemin, "json", chemin.parent / "relu")
    return [{k: str(v) for k, v in l.items()} for l in json.loads(chemin.read_text(encoding="utf-8"))]


@pytest.mark.parametrize("fam,entree,cible", PAIRES, ids=[f"{e}-vers-{c}" for _, e, c in PAIRES])
def test_conversion(echantillons, tmp_path, monkeypatch, fam, entree, cible):
    monkeypatch.setattr(bureautique, "soffice_exe", lambda: None)   # un Word en PDF par Fily seul (par LibreOffice : test_bureautique)
    sortie = convertir(echantillons[entree], cible, tmp_path)
    entree = formats.SYNONYMES.get(entree, entree)
    assert sortie.suffix == f".{cible}" and sortie.stat().st_size > 0
    # texte brut vers Markdown : le même texte, sans rien qui trahisse du Markdown
    assert detecter_fichier(sortie, "sans_extension") == cible or (entree, cible) == ("txt", "md")
    if fam == "image" and cible != "pdf":   # une icône est carrée : l'image y est centrée, sans perte de définition
        assert Image.open(sortie).size == ((48, 48) if "ico" in (entree, cible) else (48, 32))
    elif fam in ("audio", "video"):
        assert 0.7 <= media.duree(media.ffmpeg_exe(), sortie) <= 1.5
    elif fam == "data":
        (tmp_path / "relu").mkdir()
        assert _lignes(sortie) == LIGNES
    elif cible == "html":
        assert "<h1" in sortie.read_text(encoding="utf-8") or "Compte rendu" in sortie.read_text(encoding="utf-8")
    elif cible in ("md", "txt"):
        texte = sortie.read_text(encoding="utf-8")
        assert "Compte rendu" in texte and "alert" not in texte   # contenu gardé, script jamais recopié
        if entree in ("html", "docx", "md"):   # titre et gras reconnus
            assert texte.startswith("# Compte rendu") and "**11 décembre**" in texte if cible == "md" else "**" not in texte


@pytest.mark.skipif(bureautique.soffice_exe() is None, reason="LibreOffice non installé")
@pytest.mark.parametrize("entree", [e for e, cibles in formats.PAR_LIBREOFFICE.items() if "pdf" in cibles])
def test_classeur_en_pdf(echantillons, tmp_path, entree):
    with pypdfium2.PdfDocument(convertir(echantillons[entree], "pdf", tmp_path)) as pdf:
        texte = pdf[0].get_textpage().get_text_range()
    assert all(valeur in texte for ligne in LIGNES for valeur in ligne.values())


def test_tableau_colonnes_en_double_et_cellule_sur_deux_lignes(tmp_path):
    """Deux colonnes « Nom » : aucune n'écrase l'autre. Une adresse sur deux lignes garde son retour à la ligne."""
    from openpyxl import Workbook
    from conversion import donnees
    csv_ = tmp_path / "t.csv"
    csv_.write_bytes('Nom;Ville;Nom\r\nAda;"12 rue A\r\n75001 Paris";Lovelace\r\n'.encode())
    attendu = [{"Nom": "Ada", "Ville": "12 rue A\r\n75001 Paris", "Nom (2)": "Lovelace"}]
    assert donnees.lire_csv(csv_) == attendu
    classeur = Workbook()
    classeur.active.append(["Nom", "Ville", "Nom"])
    classeur.active.append(["Ada", "Paris", "Lovelace"])
    classeur.save(tmp_path / "t.xlsx")
    assert donnees.lire_xlsx(tmp_path / "t.xlsx") == [{"Nom": "Ada", "Ville": "Paris", "Nom (2)": "Lovelace"}]


def test_texte_en_egal_reste_du_texte_dans_le_xlsx(tmp_path):
    from conversion import donnees
    from openpyxl import load_workbook
    texte = '=WEBSERVICE("https://exemple.test/")'
    donnees.ecrire_xlsx([{"=1+1": texte, "prix": 3}], tmp_path / "t.xlsx")
    cellules = [c for rangee in load_workbook(tmp_path / "t.xlsx").active.iter_rows() for c in rangee]
    assert [c.value for c in cellules] == ["=1+1", "prix", texte, 3]
    assert [c.data_type for c in cellules] == ["s", "s", "s", "n"]
