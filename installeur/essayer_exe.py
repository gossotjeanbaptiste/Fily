"""Lance dist/Fily/Fily.exe et lui fait convertir un petit fichier de chaque sorte : une bibliothèque oubliée par
PyInstaller ne se voit que là, les tests tournant sur le code. Sort en erreur au premier échec.

    python installeur/essayer_exe.py

Lancé par publier.yml avant l'installeur. Fily doit être fermé (un seul à la fois sur ce PC).
"""
import io
import json
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
import wave
import zipfile
from pathlib import Path

import imageio_ffmpeg

RACINE = Path(__file__).resolve().parent.parent
URL = "http://127.0.0.1:47815"
sys.path.insert(0, str(RACINE / "tests"))


def demander(chemin, corps=None, genre="application/json"):
    requete = urllib.request.Request(URL + chemin, data=corps, headers={"Content-Type": genre} if corps is not None else {})
    with urllib.request.urlopen(requete, timeout=60) as r:
        return r.read()


def convertir(nom, contenu, cible, chemin="/api/convert", **champs):
    """(nom du résultat, ses octets), ou (None, message d'erreur)."""
    limite = uuid.uuid4().hex
    corps = b"".join(f'--{limite}\r\nContent-Disposition: form-data; name="{c}"\r\n\r\n{v}\r\n'.encode() for c, v in {"target": cible, **champs}.items())
    corps += f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="{nom}"\r\n\r\n'.encode() + contenu + f"\r\n--{limite}--\r\n".encode()
    return attendre(json.loads(demander(chemin, corps, f"multipart/form-data; boundary={limite}")))


def attendre(reponse):
    """Résultat de la tâche lancée ; la réponse elle-même si elle n'en a pas lancé (fichier reçu)."""
    jid = reponse.get("id")
    if not jid or len(reponse) > 1:
        return reponse
    fin = time.monotonic() + 300   # le modèle qui enlève le fond (178 Mo) se télécharge pendant l'essai
    while time.monotonic() < fin:
        tache = json.loads(demander(f"/api/job/{jid}"))
        if tache["status"] == "error":
            return None, tache["error"]
        if tache["status"] == "done":
            return tache["name"], demander(f"/api/download/{jid}")
        time.sleep(0.2)
    return None, "trop long"


def fichiers():
    """(nom, contenu, sortie, champs en plus, début attendu du résultat)."""
    import fichiers_essai
    import imagecodecs
    import numpy
    import pillow_heif
    import trimesh
    from PIL import Image
    pillow_heif.register_heif_opener()
    image = Image.linear_gradient("L").convert("RGB")

    def en(format, **options):
        f = io.BytesIO()
        image.save(f, format, **options)
        return f.getvalue()
    son = io.BytesIO()
    with wave.open(son, "wb") as w:
        w.setparams((1, 2, 8000, 0, "NONE", ""))
        w.writeframes(b"\x00\x10" * 8000)
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"><rect width="9" height="9" fill="red"/></svg>'
    pdf, jpg = b"%PDF", b"\xff\xd8\xff"
    yield "photo.png", en("PNG"), "jpg", {}, jpg
    import py7zr
    septz = io.BytesIO()
    with py7zr.SevenZipFile(septz, "w") as z:
        z.write(Path(__file__), "note.txt")
    yield "notes.7z", septz.getvalue(), "zip", {}, b"PK"
    yield "config.yaml", b"nom: Fily", "json", {}, b"{"
    yield "film.srt", b"1\n00:00:01,000 --> 00:00:02,000\nBonjour\n", "vtt", {}, b"WEBVTT"
    yield "photo.png", en("PNG"), "avif", {}, b""
    yield "photo.heic", en("HEIF"), "png", {}, b"\x89PNG"
    yield "photo.jxl", imagecodecs.jpegxl_encode(numpy.asarray(image)), "png", {}, b"\x89PNG"
    yield "photo.dng", fichiers_essai.dng(), "jpg", {}, jpg
    yield "dessin.svg", svg, "png", {}, b"\x89PNG"
    yield "pages.pdf", en("PDF", save_all=True, append_images=[image]), "png", {}, b"PK"
    yield "note.md", "# Été\n\nŁódź, **Привет**\n".encode(), "pdf", {}, pdf
    yield "note.md", b"# Titre\n\nTexte\n", "docx", {}, b"PK"
    yield "table.csv", b"a;b\n1;2\n3;4\n", "xlsx", {}, b"PK"
    yield "cube.stl", trimesh.creation.box().export(file_type="stl"), "3mf", {}, b"PK"
    yield "son.wav", son.getvalue(), "mp3", {}, b"ID3"
    yield "piece.bgcode", fichiers_essai.bgcode(), "gcode", {}, b"; generated"
    yield "sujet.png", en("PNG"), "png", {"fond": "1"}, b"\x89PNG"
    yield "lourde.png", en("PNG"), "alleger", {"exigences": '{"poids": 1500, "formats": ["avif", "webp"]}'}, b""
    bruit = Image.effect_noise((900, 900), 80).convert("RGB")
    lourd, word = io.BytesIO(), io.BytesIO()
    bruit.save(lourd, "PDF", quality=95)
    with zipfile.ZipFile(word, "w") as z:
        z.writestr("word/document.xml", "a" * 90_000)
    yield "lourd.pdf", lourd.getvalue(), "alleger", {"exigences": '{"poids": 200000, "formats": ["jpg"]}'}, pdf
    yield "lourd.docx", word.getvalue(), "alleger", {"exigences": '{"poids": 5000, "formats": ["jpg"]}'}, b"PK"
    yield "lourd.wav", son.getvalue(), "alleger", {"exigences": '{"poids": 9000, "formats": ["mp3"]}'}, b"ID3"


def main():
    from PIL import Image
    try:
        demander("/api/info")
        sys.exit("Fily tourne déjà : quittez-le d'abord.")
    except OSError:
        pass
    fily = subprocess.Popen([str(RACINE / "dist" / "Fily" / "Fily.exe")])
    rates = 0
    try:
        for _ in range(120):
            try:
                demander("/api/info")
                break
            except OSError:
                time.sleep(0.5)
        else:
            sys.exit("Fily.exe ne répond pas.")
        for nom, contenu, cible, champs, debut in fichiers():
            sortie, resultat = convertir(nom, contenu, cible, **champs)
            # un dégradé n'a pas forcément de sujet : ce message prouve que le modèle a tourné
            bon = resultat.startswith(debut) if sortie else resultat.startswith(("Aucun sujet", "No subject"))   # Fily suit la langue de Windows
            rates += not bon
            print("ok   " if bon else "RATÉ ", nom, "vers", cible, "" if sortie else f": {resultat}", flush=True)
        recu = convertir("photo.png", next(fichiers())[1], "", "/api/pdf/ajouter")
        sortie, resultat = attendre(json.loads(demander("/api/pdf/creer", json.dumps(
            {"pages": [{"id": recu["id"], "page": 0, "tour": 90}], "mot_de_passe": "essai"}).encode())))
        rates += not sortie or b"/Encrypt" not in resultat
        print("ok   " if sortie else "RATÉ ", "page PDF, avec mot de passe", "" if sortie else f": {resultat}", flush=True)
        recu = convertir("pages.pdf", {f[0]: f[1] for f in fichiers()}["pages.pdf"], "", "/api/filigrane/ajouter")
        sortie, resultat = attendre(json.loads(demander("/api/filigrane/creer", json.dumps(
            {"ids": [recu["id"]], "texte": "Copie", "position": "partout", "opacite": 30, "taille": 5}).encode())))
        rates += not sortie or not resultat.startswith(b"%PDF")
        print("ok   " if sortie else "RATÉ ", "page Filigrane", "" if sortie else f": {resultat}", flush=True)
        feuille, scan = Image.new("RGB", (300, 200), "white"), io.BytesIO()
        feuille.paste((20, 30, 90), (100, 80, 200, 90))
        feuille.save(scan, "PNG")
        signee = str(convertir("signature.png", scan.getvalue(), "", "/api/signature/photo").get("image")).startswith("data:image/png")
        rates += not signee
        print("ok   " if signee else "RATÉ ", "page PDF, signature", flush=True)
        recu = convertir("photo.png", next(fichiers())[1], "", "/api/retoucher/ajouter")
        sortie, resultat = attendre(json.loads(demander("/api/retoucher/creer", json.dumps(
            {"id": recu["id"], "tours": 1, "miroir": True, "cadre": [0, 0, 50, 90], "zones": [[5, 5, 20, 20]], "flou": True, "largeur": 100, "format": "webp"}).encode())))
        rates += not sortie or not resultat.startswith(b"RIFF")
        print("ok   " if sortie else "RATÉ ", "page Retoucher", "" if sortie else f": {resultat}", flush=True)
        recu = convertir("son.wav", {f[0]: f[1] for f in fichiers()}["son.wav"], "", "/api/couper/ajouter")
        sortie, resultat = attendre(json.loads(demander("/api/couper/lancer", json.dumps({"id": recu["id"], "debut": 0.2, "fin": 0.7}).encode())))
        rates += not sortie or not resultat.startswith(b"RIFF")
        print("ok   " if sortie else "RATÉ ", "page Couper", "" if sortie else f": {resultat}", flush=True)
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=320x240:d=1", f"{d}/film.mp4"], check=True)
            film = Path(d, "film.mp4").read_bytes()
        recu = convertir("film.mp4", film, "", "/api/couper/ajouter")
        clip = {"id": recu["id"], "debut": 0, "fin": recu["duree"], "tour": 90, "place": 0.5}
        sortie, resultat = attendre(json.loads(demander("/api/couper/assembler", json.dumps({"clips": [clip, clip], "cadrage": "vertical", "son": "normal"}).encode())))
        rates += not sortie or resultat[4:8] != b"ftyp"
        print("ok   " if sortie else "RATÉ ", "page Couper, assembler", "" if sortie else f": {resultat}", flush=True)
        style = {"taille": 8, "couleur": "jaune", "fond": "bande", "position": "bas"}
        sortie, resultat = attendre(json.loads(demander("/api/sous-titres/creer", json.dumps({"id": recu["id"], "lignes": [{"debut": 0, "fin": 1, "texte": "Été"}],
                                                                                             "langue": "fr", "format": "incruste", "style": style}).encode())))
        rates += not sortie or resultat[4:8] != b"ftyp"
        print("ok   " if sortie else "RATÉ ", "page Sous-titres, texte incrusté", "" if sortie else f": {resultat}", flush=True)
        auteur = io.BytesIO()
        exif = Image.Exif()
        exif[0x013B] = "Camille"
        Image.new("RGB", (9, 9)).save(auteur, "JPEG", exif=exif)
        recu = convertir("photo.jpg", auteur.getvalue(), "", "/api/infos/ajouter")
        sortie, resultat = attendre(json.loads(demander("/api/infos/retirer", json.dumps({"id": recu["id"], "garder": []}).encode())))
        rates += not sortie or b"Camille" in resultat
        print("ok   " if sortie else "RATÉ ", "infos cachées", "" if sortie else f": {resultat}", flush=True)
        try:
            langues = json.loads(demander("/api/texte/langues"))
        except urllib.error.HTTPError as e:   # Windows sans moteur de lecture, comme certains serveurs
            langues = []
            print("       page Texte, moteur absent :", json.loads(e.read())["error"], flush=True)
        if langues:
            recu = convertir("photo.png", {f[0]: f[1] for f in fichiers()}["photo.png"], "", "/api/pdf/ajouter")
            sortie, resultat = attendre(json.loads(demander("/api/texte/lire", json.dumps({"id": recu["id"], "langue": langues[0]["code"]}).encode())))
            rates += not sortie
            print("ok   " if sortie else "RATÉ ", "page Texte", "" if sortie else f": {resultat}", flush=True)
        en_fenetre = json.loads(demander("/api/montrer", b""))["ok"]   # sinon Fily est parti dans le navigateur
        rates += not en_fenetre
        print("ok   " if en_fenetre else "RATÉ ", "fenêtre de Fily", flush=True)
        # une seconde de silence : whisper démarre, charge son modèle (190 Mo, téléchargé pendant l'essai) et n'entend rien
        recu = convertir("son.wav", {f[0]: f[1] for f in fichiers()}["son.wav"], "", "/api/couper/ajouter")
        sortie, resultat = attendre(json.loads(demander("/api/sous-titres/ecouter", json.dumps({"id": recu["id"], "langue": "fr", "modele": "rapide"}).encode())))
        rates += not sortie
        print("ok   " if sortie else "RATÉ ", "page Sous-titres", "" if sortie else f": {resultat}", flush=True)
        demander("/api/quit", b"")
        fily.wait(30)
    finally:
        fily.kill()
    if rates:
        sys.exit(f"{rates} conversion(s) ratée(s) dans Fily.exe.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
