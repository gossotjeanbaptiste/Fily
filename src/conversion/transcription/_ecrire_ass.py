from conversion import transcription


def _ecrire_ass(lignes, taille_image, style):
    """Fichier ASS (le format que ffmpeg dessine dans l'image) de ces lignes. taille_image : celle de la vidéo telle qu'on la
    voit ; style : {taille, couleur, fond, position}, taille en % du petit côté de l'image."""
    largeur, hauteur = taille_image
    cote = min(taille_image)
    corps, bande = cote * style["taille"] / 100, style["fond"] == "bande"

    def temps(secondes):
        cs = round(secondes * 100)
        return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"

    def propre(texte):   # « { » ouvre un réglage et « \ » une commande : à montrer tels quels
        texte = texte.replace("\\", "\\\u2060").replace("{", r"\{").replace("}", r"\}")
        return r"\N".join(" ".join(t.split()) for t in texte.splitlines() if t.strip())

    reglages = ["Style: Fily", "Arial", f"{corps:.1f}", transcription.COULEURS[style["couleur"]], "&H00FFFFFF", "&H00000000", "&H00000000", "-1,0,0,0,100,100,0,0",
                "3" if bande else "1", f"{corps * (.2 if bande else .07):.1f}", "0", str(transcription.POSITIONS[style["position"]]),
                str(round(largeur * .05)), str(round(largeur * .05)), str(round(cote * .06)), "1"]
    return "\n".join([
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {largeur}", f"PlayResY: {hauteur}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
        "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding", ",".join(reglages), "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        *(f"Dialogue: 0,{temps(ligne['debut'])},{temps(ligne['fin'])},Fily,,0,0,0,,{propre(ligne['texte'])}" for ligne in lignes), ""])
