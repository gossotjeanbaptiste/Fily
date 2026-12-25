def _signe(lu):
    """Vrai si ce PDF, ouvert par pypdf, porte une signature numérique."""
    formulaire = lu.trailer["/Root"].get("/AcroForm")
    return formulaire is not None and bool(int(formulaire.get_object().get("/SigFlags", 0)) & 1)
