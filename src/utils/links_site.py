import os


def link_site(caminho):
    """Endereço do caminho (ex.: "/jogos") no site, ou None sem SITE_URL válida (http/https)."""
    base = (os.getenv("SITE_URL") or "").strip().rstrip("/")
    if not base.lower().startswith(("http://", "https://")):
        return None
    return f"{base}{caminho}"
