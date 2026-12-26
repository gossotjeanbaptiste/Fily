from datetime import datetime, timedelta, timezone

import conversion
import langue


def _lire_msg(source):
    """E-mail .msg d'Outlook (fichier OLE) -> dict, comme _lire_eml. Ses propriétés MAPI sont des flux nommés
    __substg1.0_<code><type> (001F : texte UTF-16, 001E : texte 8 bits, 0102 : octets) ; la date est dans le flux
    __properties_version1.0."""
    import olefile
    try:
        ole = olefile.OleFileIO(str(source))
    except Exception as e:
        raise conversion.ErreurConversion("E-mail Outlook illisible.") from e
    with ole:
        def texte(code, dossier=""):
            for suffixe, codage in (("001F", "utf-16-le"), ("001E", "cp1252")):
                nom = f"{dossier}__substg1.0_{code}{suffixe}"
                if ole.exists(nom):
                    return ole.openstream(nom).read().decode(codage, errors="replace").rstrip("\x00")
            return ""
        nom_html = "__substg1.0_10130102"
        html = conversion._decoder(ole.openstream(nom_html).read()).rstrip("\x00") if ole.exists(nom_html) else None
        nom, adresse = texte("0C1A"), texte("5D01") or texte("0C1F")
        pieces = [texte("3707", f"{d[0]}/") or texte("3704", f"{d[0]}/") or langue.message("sans nom")
                  for d in ole.listdir(streams=False, storages=True) if len(d) == 1 and d[0].startswith("__attach_version1.0_")]
        return {"sujet": texte("0037"), "de": f"{nom} <{adresse}>" if nom and adresse and nom != adresse else nom or adresse,
                "a": texte("0E04"), "cc": texte("0E03"), "date": _date(ole), "html": html, "texte": texte("1000") or None,
                "pieces": pieces}


def _date(ole):
    """Date d'envoi (PR_CLIENT_SUBMIT_TIME, 0x0039), sinon de réception (0x0E06) : un FILETIME en temps universel."""
    if not ole.exists("__properties_version1.0"):
        return None
    brut = ole.openstream("__properties_version1.0").read()
    dates = {}
    for i in range(32, len(brut) - 15, 16):   # en-tête de 32 octets, puis une propriété par 16 octets
        balise = int.from_bytes(brut[i:i + 4], "little")
        if balise & 0xFFFF == 0x0040:   # type date
            dates[balise >> 16] = int.from_bytes(brut[i + 8:i + 16], "little")
    valeur = dates.get(0x0039) or dates.get(0x0E06)
    return datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=valeur // 10) if valeur else None
