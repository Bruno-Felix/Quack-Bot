import requests

URL_STATUS = "https://api.cartola.globo.com/mercado/status"
URL_RODADA = "https://api.cartola.globo.com/partidas/{rodada}"
TOTAL_RODADAS = 38


def get_temporada():
    response = requests.get(URL_STATUS, timeout=10)
    response.raise_for_status()
    return response.json()["temporada"]


def get_partidas_rodada(rodada):
    response = requests.get(URL_RODADA.format(rodada=rodada), timeout=10)
    response.raise_for_status()

    return [
        {
            "partida_id": p["partida_id"],
            "rodada": rodada,
            "partida_data": p.get("partida_data"),
            "clube_casa_id": p["clube_casa_id"],
            "clube_visitante_id": p["clube_visitante_id"],
            "placar_casa": p.get("placar_oficial_mandante"),
            "placar_visitante": p.get("placar_oficial_visitante"),
        }
        for p in response.json().get("partidas", [])
    ]


def get_todas_partidas():
    """Calendário completo da temporada (rodadas 1 a 38), com placares.

    Inclui os jogos adiados, que a API marca como `valida: false` mas que contam
    na tabela. Chamada bloqueante: use em asyncio.to_thread.
    """
    temporada = get_temporada()
    partidas = []

    for rodada in range(1, TOTAL_RODADAS + 1):
        partidas.extend(get_partidas_rodada(rodada))

    return temporada, partidas
