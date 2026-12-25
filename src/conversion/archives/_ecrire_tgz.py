import tarfile


def _ecrire_tgz(entrees, sortie):
    with tarfile.open(sortie, "w:gz", compresslevel=6) as t:
        for nom, date, taille, f in entrees:
            info = tarfile.TarInfo(nom)
            info.mtime, info.size = int(date), taille
            info.type, info.mode = (tarfile.REGTYPE, 0o644) if f else (tarfile.DIRTYPE, 0o755)
            t.addfile(info, f)
