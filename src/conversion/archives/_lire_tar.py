import tarfile


def _lire_tar(source, dossier):
    """Entrées d'un TAR ou d'un TAR.GZ, comme _lire_zip. Un lien devient une copie du fichier visé ; un lien cassé est laissé."""
    with tarfile.open(source) as t:
        for m in t:
            if m.isdir():
                yield m.name, m.mtime, 0, None
                continue
            try:
                f = t.extractfile(m)
            except KeyError:   # lien vers un fichier absent de l'archive
                continue
            if f:
                with f:
                    taille = f.seek(0, 2)
                    f.seek(0)
                    yield m.name, m.mtime, taille, f
