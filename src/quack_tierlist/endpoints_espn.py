from datetime import datetime
from zoneinfo import ZoneInfo

import requests

CAMINHO_SCOREBOARD = "/apis/site/v2/sports/soccer/bra.1/scoreboard"
# O segundo host devolve o mesmo JSON; é tentado quando o primeiro recusa (403).
HOSTS_ESPN = ("https://site.api.espn.com", "https://site.web.api.espn.com")

# A CDN da ESPN pode recusar (403) requisições sem cabeçalhos de navegador,
# principalmente vindas de servidores (ex.: Square Cloud).
CABECALHOS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

FUSO_BRASIL = ZoneInfo("America/Sao_Paulo")

# Único encerramento cujo placar vale: tempo normal, sem prorrogação, W.O. ou interrupção.
STATUS_FIM_DE_JOGO = "STATUS_FULL_TIME"


def _converter_data(data_utc):
    """'2027-01-27T20:00Z' (com ou sem segundos) -> 'YYYY-MM-DD HH:MM:SS' em Brasília."""
    formato = "%Y-%m-%dT%H:%M:%SZ" if data_utc.count(":") == 2 else "%Y-%m-%dT%H:%MZ"
    data = datetime.strptime(data_utc, formato).replace(tzinfo=ZoneInfo("UTC"))
    return data.astimezone(FUSO_BRASIL).strftime("%Y-%m-%d %H:%M:%S")


def _ler_placar(casa, visitante):
    """(gols do mandante, gols do visitante), ou (None, None) se algum estiver ausente ou inválido."""
    gols = [str(competidor.get("score", "")) for competidor in (casa, visitante)]
    if not all(texto.isdecimal() for texto in gols):
        return None, None

    return int(gols[0]), int(gols[1])


def montar_partida(evento):
    """Evento do scoreboard no formato de partida (usado pela tierlist e pelo Quack Bet)."""
    competicao = evento["competitions"][0]
    times = {c["homeAway"]: c for c in competicao["competitors"]}
    casa, visitante = times["home"], times["away"]

    situacao = evento["status"]["type"]
    encerrado = situacao["completed"] and situacao.get("name") == STATUS_FIM_DE_JOGO
    placar_casa, placar_visitante = _ler_placar(casa, visitante) if encerrado else (None, None)

    return {
        "partida_id": int(evento["id"]),
        "rodada": None,
        "partida_data": _converter_data(evento["date"]),
        "clube_casa_id": int(casa["team"]["id"]),
        "clube_visitante_id": int(visitante["team"]["id"]),
        "placar_casa": placar_casa,
        "placar_visitante": placar_visitante,
        "encerrado": encerrado,
    }


def _buscar_scoreboard(temporada):
    """JSON do scoreboard da temporada. Tenta o próximo host só quando a ESPN responde 403."""
    for host in HOSTS_ESPN:
        response = requests.get(
            host + CAMINHO_SCOREBOARD,
            params={"dates": temporada, "limit": 500},
            headers=CABECALHOS,
            timeout=15,
        )
        if response.status_code != 403:
            response.raise_for_status()
            return response.json()

    raise RuntimeError("a ESPN recusou a conexão (403) a partir deste servidor, nos dois endereços da API.")


def buscar_eventos_espn(temporada):
    """Eventos crus da temporada. Levanta ValueError se a ESPN não devolver nenhum.

    Chamada bloqueante: use em asyncio.to_thread.
    """
    eventos = _buscar_scoreboard(temporada).get("events", [])
    if not eventos:
        raise ValueError(f"A ESPN não devolveu jogos para {temporada}.")

    return eventos


def get_partidas_espn(temporada):
    """Calendário e placares da temporada pela API da ESPN.

    Devolve (temporada, partidas) no formato de endpoints_partidas.get_todas_partidas.
    A ESPN não informa a rodada, então ela fica None. O placar só vale com o jogo
    encerrado em tempo normal ("encerrado"); encerrado com placar inválido fica None.
    Chamada bloqueante: use em asyncio.to_thread.
    """
    return temporada, [montar_partida(evento) for evento in buscar_eventos_espn(temporada)]
