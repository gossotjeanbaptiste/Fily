import json
import mise_a_jour


def derniere_version(depot):
    """{"version", "msi", "sha256", "nom", "page"} de la dernière version publiée (URLs de téléchargement, page des
    nouveautés sur GitHub), ou None."""
    req = mise_a_jour.urllib.request.Request(mise_a_jour.API.format(depot=depot), headers=mise_a_jour.ENTETES)
    with mise_a_jour.urllib.request.urlopen(req, timeout=5) as r:
        d = json.loads(r.read())
    assets = {a.get("name", ""): a.get("browser_download_url", "") for a in d.get("assets") or []}
    msi = next((n for n in assets if n.lower().endswith(".msi")), None)
    sha = next((n for n in assets if msi and n.lower() == (msi + ".sha256").lower()), None)
    if not msi or not sha:
        return None
    return {"version": d.get("tag_name", ""), "msi": assets[msi], "sha256": assets[sha], "nom": msi,
            "page": d.get("html_url", "")}
