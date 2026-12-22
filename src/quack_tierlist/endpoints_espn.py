from datetime import datetime
from zoneinfo import ZoneInfo

import requests

URL_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/soccer/bra.1/scoreboard"

FUSO_BRASIL = ZoneInfo("America/Sao_Paulo")


def _converter_data(data_utc):
    """'2027-01-27T20:00Z' (com ou sem segundos) -> 'YYYY-MM-DD HH:MM:SS' em Brasília."""
    formato = "%Y-%m-%dT%H:%M:%SZ" if data_utc.count(":") == 2 else "%Y-%m-%dT%H:%MZ"
    data = datetime.strptime(data_utc, formato).replace(tzinfo=ZoneInfo("UTC"))
    return data.astimezone(FUSO_BRASIL).strftime("%Y-%m-%d %H:%M:%S")


def _montar_partida(evento):
    competicao = evento["competitions"][0]
    times = {c["homeAway"]: c for c in competicao["competitors"]}
    casa, visitante = times["home"], times["away"]

    encerrado = evento["status"]["type"]["completed"]

    return {
        "partida_id": int(evento["id"]),
        "rodada": None,
        "partida_data": _converter_data(evento["date"]),
        "clube_casa_id": int(casa["team"]["id"]),
        "clube_visitante_id": int(visitante["team"]["id"]),
        "placar_casa": int(casa["score"]) if encerrado else None,
        "placar_visitante": int(visitante["score"]) if encerrado else None,
    }


def get_partidas_espn(temporada):
    """Calendário e placares da temporada pela API da ESPN.

    Devolve (temporada, partidas) no formato de endpoints_partidas.get_todas_partidas.
    A ESPN não informa a rodada, então ela fica None. O placar só vale com o jogo
    encerrado. Chamada bloqueante: use em asyncio.to_thread.
    """
    response = requests.get(
        URL_SCOREBOARD,
        params={"dates": temporada, "limit": 500},
        timeout=15,
    )
    response.raise_for_status()

    eventos = response.json().get("events", [])
    if not eventos:
        raise ValueError(f"A ESPN não devolveu jogos para {temporada}.")

    return temporada, [_montar_partida(evento) for evento in eventos]
