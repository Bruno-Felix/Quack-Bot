import json
from functools import lru_cache
from pathlib import Path

PASTA_DADOS = Path(__file__).parent.parent / "data"

# Cada temporada tem seu arquivo: 2026 usa IDs do Cartola, 2027 usa IDs da ESPN.
TIMES_POR_TEMPORADA = {
    2026: "times_br.json",
    2027: "times_br_2027.json",
}


def arquivo_times(temporada):
    """Arquivo da temporada. Ano sem entrada usa o mais recente anterior; sem ano usa 2026."""
    if temporada is None:
        return TIMES_POR_TEMPORADA[min(TIMES_POR_TEMPORADA)]

    anteriores = [ano for ano in TIMES_POR_TEMPORADA if ano <= int(temporada)]
    ano = max(anteriores) if anteriores else min(TIMES_POR_TEMPORADA)
    return TIMES_POR_TEMPORADA[ano]


@lru_cache(maxsize=None)
def _carregar_clubes(arquivo):
    with (PASTA_DADOS / arquivo).open(encoding="utf-8") as file:
        return {str(clube["id"]): clube for clube in json.load(file)}


def get_clube(clube_id, temporada=None):
    """Clube (dict com nome, abreviacao, id, emoji) da temporada, ou None se não existir."""
    return _carregar_clubes(arquivo_times(temporada)).get(str(clube_id))


def nome_clube(clube_id, temporada):
    """Nome do clube na temporada; "Clube {id}" se não estiver cadastrado."""
    clube = get_clube(clube_id, temporada)
    return clube["nome"] if clube else f"Clube {clube_id}"


def titulo_confronto(casa_id, visitante_id, temporada):
    """Título no formato emoji Casa x Visitante emoji, omitindo o emoji que não existir."""
    emoji_casa = (get_clube(casa_id, temporada) or {}).get("emoji")
    emoji_visitante = (get_clube(visitante_id, temporada) or {}).get("emoji")
    partes = [
        emoji_casa,
        nome_clube(casa_id, temporada),
        "x",
        nome_clube(visitante_id, temporada),
        emoji_visitante,
    ]
    return " ".join(parte for parte in partes if parte)


def clubes_da_temporada(temporada):
    """Todos os clubes cadastrados no JSON da temporada (dicts com nome, abreviacao, id, emoji)."""
    return list(_carregar_clubes(arquivo_times(temporada)).values())


def clubes_sem_cadastro(ids_clubes, temporada):
    """IDs (ordenados) que não existem no cadastro de clubes da temporada."""
    return sorted(c for c in set(ids_clubes) if not get_clube(c, temporada))
