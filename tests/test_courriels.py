"""E-mails .eml et .msg : reconnus à leur contenu, convertis en HTML (sans script ni chargement), PDF et texte."""
import struct
from datetime import datetime, timezone

import pypdfium2
import pytest

import fichiers_essai
from conversion import convertir
from detection import detecter_fichier

EML = """From: Ada Lovelace <ada@exemple.fr>
To: Charles Babbage <charles@exemple.fr>
Subject: =?utf-8?q?Compte_rendu_de_r=C3=A9union?=
Date: Thu, 11 Dec 2026 14:30:00 +0100
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="limite"

--limite
Content-Type: text/html; charset=utf-8

<html><head><script>alert(1)</script></head><body><p>Budget <b>validé</b>.</p><img src="https://espion.exemple/p.gif"></body></html>
--limite
Content-Type: application/pdf; name="devis.pdf"
Content-Disposition: attachment; filename="devis.pdf"
Content-Transfer-Encoding: base64

JVBERi0xLjQK
--limite--
"""


# les deux e-mails partent au même instant (14:30 à Paris) : affichés à l'heure du PC, quelle qu'elle soit
HEURE_ICI = datetime(2026, 12, 11, 13, 30, tzinfo=timezone.utc).astimezone().strftime("%d/%m/%Y %H:%M")


def _msg(chemin):
    t = lambda s: s.encode("utf-16-le")
    temps = int((datetime(2026, 12, 11, 13, 30) - datetime(1601, 1, 1)).total_seconds() * 10_000_000)
    proprietes = b"\x00" * 32 + struct.pack("<IIQ", (0x0039 << 16) | 0x0040, 6, temps)
    chemin.write_bytes(fichiers_essai.ole({
        "__substg1.0_0037001F": t("Commande Outlook"), "__substg1.0_0C1A001F": t("Ada Lovelace"),
        "__substg1.0_5D01001F": t("ada@exemple.fr"), "__substg1.0_0E04001F": t("Charles Babbage"),
        "__substg1.0_1000001F": t("Bonjour,\n\nVoici la commande."), "__properties_version1.0": proprietes,
        "__attach_version1.0_#00000000/__substg1.0_3707001F": t("bon.xlsx")}))
    return chemin


@pytest.fixture
def eml(tmp_path):
    chemin = tmp_path / "reunion.eml"
    chemin.write_bytes(EML.encode("utf-8"))
    return chemin


def test_reconnus_a_leur_contenu(eml, tmp_path):
    assert detecter_fichier(eml, "message") == "eml"
    assert detecter_fichier(_msg(tmp_path / "commande.msg"), "message") == "msg"


def test_eml_en_html_sans_script_ni_chargement(eml, tmp_path):
    page = convertir(eml, "html", tmp_path).read_text(encoding="utf-8")
    assert "<h1>Compte rendu de réunion</h1>" in page and "Ada Lovelace &lt;ada@exemple.fr&gt;" in page
    assert HEURE_ICI in page and "devis.pdf" in page and "Budget <b>validé</b>" in page
    assert "<script" not in page and "default-src 'none'" in page   # l'image espionne ne se chargera pas


def test_eml_ne_renvoie_vers_aucun_site(tmp_path):
    """<meta http-equiv="refresh"> ouvrirait un site dès l'ouverture de la page, même coupée en deux pour ruser."""
    piege = ('<META HTTP-EQUIV="refresh" content="0;url=http://exemple.fr/a">'
             '<me<meta>ta http-equiv="refresh" content="0;url=http://exemple.fr/b"><me<!-- -->ta http-equiv="refresh" content="0">')
    (tmp_path / "piege.eml").write_text("From: a@exemple.fr\nTo: b@exemple.fr\nSubject: Piège\nMIME-Version: 1.0\n"
                                        f"Content-Type: text/html; charset=utf-8\n\n<html><body>{piege}Bonjour</body></html>", encoding="utf-8")
    page = convertir(tmp_path / "piege.eml", "html", tmp_path).read_text(encoding="utf-8")
    assert page.lower().count("<meta") == 3 and "Bonjour" in page   # encodage, protection et taille d'écran : ceux de Fily
    assert "Bonjour" in convertir(tmp_path / "piege.eml", "txt", tmp_path).read_text(encoding="utf-8")
    assert convertir(tmp_path / "piege.eml", "pdf", tmp_path).read_bytes().startswith(b"%PDF")


def test_eml_en_texte_et_pdf(eml, tmp_path):
    texte = convertir(eml, "txt", tmp_path).read_text(encoding="utf-8")
    assert "Compte rendu de réunion" in texte and "Budget validé" in texte and "alert" not in texte
    assert convertir(eml, "pdf", tmp_path).read_bytes().startswith(b"%PDF")


def test_msg_outlook(tmp_path):
    msg = _msg(tmp_path / "commande.msg")
    texte = convertir(msg, "txt", tmp_path).read_text(encoding="utf-8")
    for attendu in ("Commande Outlook", "Ada Lovelace <ada@exemple.fr>", "Charles Babbage", HEURE_ICI,
                    "bon.xlsx", "Voici la commande."):
        assert attendu in texte, attendu
    page = convertir(msg, "html", tmp_path).read_text(encoding="utf-8")
    for attendu in ("<h1>Commande Outlook</h1>", "Ada Lovelace &lt;ada@exemple.fr&gt;", "bon.xlsx", "Voici la commande."):
        assert attendu in page, attendu
    with pypdfium2.PdfDocument(convertir(msg, "pdf", tmp_path)) as pdf:
        contenu = pdf[0].get_textpage().get_text_range()
    assert "Commande Outlook" in contenu and "Voici la commande." in contenu
