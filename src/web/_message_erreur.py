import errno

import conversion


def _message_erreur(e, defaut):
    """Message montré à l'utilisateur pour l'erreur e : la vraie raison si elle est connue, sinon defaut."""
    cause = e
    while cause:   # l'erreur d'origine peut être cachée derrière un « fichier illisible »
        if isinstance(cause, OSError) and cause.errno == errno.ENOSPC:
            return conversion.DISQUE_PLEIN
        if isinstance(cause, MemoryError):
            return "Ce fichier est trop gros pour la mémoire de ce PC."
        cause = cause.__cause__ or cause.__context__
    return str(e) if isinstance(e, conversion.ErreurConversion) else defaut
