import pypdfium2

import conversion


def _ouvrir(source):
    """Le PDF ouvert par pdfium, ou une erreur claire s'il est protégé par un mot de passe ou endommagé."""
    try:
        return pypdfium2.PdfDocument(str(source))
    except pypdfium2.PdfiumError as e:
        if "password" in str(e).lower():
            raise conversion.ErreurConversion("Ce PDF est protégé par un mot de passe.") from e
        raise conversion.ErreurConversion("PDF illisible ou endommagé.") from e
