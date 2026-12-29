import os
import requests

from src.quack_tierlist.endpoints_espn import buscar_eventos_espn, montar_partida

STATUS_ADIADO = "STATUS_POSTPONED"


async def request_clubes_e_prox_rodada():
    results = requests.api.get('https://api.cartola.globo.com/partidas')
    results = results.json()

    jogos = extrair_jogos(results)

    return jogos

def extrair_jogos(json_data):
    partidas = json_data.get("partidas", [])
    
    return [
        {
            "partida_data": partida["partida_data"],
            "clube_casa_id": partida["clube_casa_id"],
            "clube_visitante_id": partida["clube_visitante_id"]
        }
        for partida in partidas
    ]

def _montar_jogo(evento):
    partida = montar_partida(evento)
    situacao = evento["status"]["type"]

    return {
        "partida_id": partida["partida_id"],
        "partida_data": partida["partida_data"],
        "clube_casa_id": partida["clube_casa_id"],
        "clube_visitante_id": partida["clube_visitante_id"],
        "horario_confirmado": evento["competitions"][0].get("timeValid") is True,
        "iniciado": situacao.get("state") in ("in", "post") or situacao["completed"],
        "duplicado": False,
        "placar_casa": partida["placar_casa"],
        "placar_visitante": partida["placar_visitante"],
        "encerrado": partida["encerrado"],
        "finalizado_na_espn": situacao["completed"],
        "situacao": situacao.get("name"),
    }


def get_lista_jogos(temporada):
    """Jogos da temporada pela ESPN, um por confronto (mandante x visitante).

    Devolve (jogos, adiados). Os eventos adiados não entram em jogos; adiados traz os
    confrontos que só têm evento adiado, ou seja, sem nova data. Jogo com "duplicado"
    tem dois ou mais eventos não adiados. Chamada bloqueante: use em asyncio.to_thread.
    """
    jogos = {}
    adiados = set()
    for evento in buscar_eventos_espn(temporada):
        # Não montar o jogo adiado: a ESPN o devolve com state "post", como se tivesse começado.
        if evento["status"]["type"].get("name") == STATUS_ADIADO:
            partida = montar_partida(evento)
            adiados.add((partida["clube_casa_id"], partida["clube_visitante_id"]))
            continue

        jogo = _montar_jogo(evento)
        confronto = (jogo["clube_casa_id"], jogo["clube_visitante_id"])
        repetido = jogos.get(confronto)
        if repetido:
            print(
                f"[espn] AVISO: confronto {confronto[0]} x {confronto[1]} repetido "
                f"(partidas {repetido['partida_id']} e {jogo['partida_id']}); usando a data mais recente."
            )
            jogo = max(repetido, jogo, key=lambda j: j["partida_data"])
            jogo["duplicado"] = True
        jogos[confronto] = jogo

    return list(jogos.values()), list(adiados - jogos.keys())