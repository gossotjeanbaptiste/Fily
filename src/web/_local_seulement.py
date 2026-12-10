from flask import abort, request


def _local_seulement():
    """Refuse les requêtes venues d'autres sites (DNS rebinding, formulaires piégés) : Fily ne répond qu'à lui-même."""
    if request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)
    origine = request.headers.get("Origin")
    if request.method == "POST" and origine and origine != request.host_url.rstrip("/"):
        abort(403)
