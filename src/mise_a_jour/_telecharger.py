import mise_a_jour


def _telecharger(url, dest, timeout=120, progression=None):
    req = mise_a_jour.urllib.request.Request(url, headers={"User-Agent": mise_a_jour.ENTETES["User-Agent"]})
    with mise_a_jour.urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0) if progression else 0
        while bloc := r.read(1 << 20):
            f.write(bloc)
            if total:
                progression(f.tell() / total)
