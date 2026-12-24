import mise_a_jour


def _telecharger(url, dest, timeout=120):
    req = mise_a_jour.urllib.request.Request(url, headers={"User-Agent": mise_a_jour.ENTETES["User-Agent"]})
    with mise_a_jour.urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        while bloc := r.read(1 << 20):
            f.write(bloc)
