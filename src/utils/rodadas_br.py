"""Rodada de cada jogo do Brasileirão, pela tabela da CBF (usado pelo bot e pelo site).

O jogo é identificado pelo confronto (mandante x visitante), com os IDs de clube da
temporada. Este módulo não importa nada do Discord nem abre bancos.
"""
import json
from functools import lru_cache
from pathlib import Path

PASTA_DADOS = Path(__file__).parent.parent / "data"

# Temporada sem entrada não tem rodadas cadastradas.
RODADAS_POR_TEMPORADA = {
    2027: "rodadas_br_2027.json",
}


@lru_cache(maxsize=None)
def carregar_rodadas(temporada):
    """{(mandante, visitante): rodada} da temporada, com os IDs como texto.

    Temporada sem arquivo devolve {}. Arquivo ausente levanta OSError, e inválido,
    ValueError (nenhum dos dois fica no cache).
    """
    arquivo = RODADAS_POR_TEMPORADA.get(temporada)
    if arquivo is None:
        return {}

    with (PASTA_DADOS / arquivo).open(encoding="utf-8") as file:
        por_rodada = json.load(file)

    try:
        return {
            (str(casa), str(visitante)): int(rodada)
            for rodada, confrontos in por_rodada.items()
            for casa, visitante in confrontos
        }
    except (AttributeError, TypeError, ValueError) as e:
        raise ValueError(f"Formato inválido em {arquivo}: {e}") from e


def rodada_do_jogo(casa, visitante, temporada):
    """Rodada (int) do confronto, ou None se não houver.

    Arquivo ausente ou inválido só gera aviso no log, para não interromper quem chama.
    """
    try:
        rodadas = carregar_rodadas(temporada)
    except (OSError, ValueError) as e:
        print(f"[rodadas] AVISO: não foi possível ler as rodadas de {temporada}: {e}")
        return None

    return rodadas.get((str(casa), str(visitante)))


def texto_com_rodada(rodada, texto=""):
    """Junta "Rodada 5" ao texto com " · ". Sem texto, só a rodada; sem rodada, o texto intacto."""
    if rodada is None:
        return texto

    return " · ".join(parte for parte in (f"Rodada {rodada}", texto) if parte)
