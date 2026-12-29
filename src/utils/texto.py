import unicodedata


def chave_alfabetica(texto):
    """Chave de ordem alfabética sem diferenciar acentos nem maiúsculas."""
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()
