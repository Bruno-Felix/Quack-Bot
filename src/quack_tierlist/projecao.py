"""Regras da tierlist e cálculo da projeção dos times.

Funções puras (sem banco nem Discord), usadas pelo bot e pelo site.
"""
from collections import defaultdict

# Quantidade de times em cada tier (fixa para todos os participantes).
TAMANHOS_TIERS = [3, 5, 5, 5, 2]

NOMES_TIERS = {
    1: "Briga pelo título",
    2: "Libertadores",
    3: "Meio de tabela",
    4: "Briga p/ não cair",
    5: "Lanternas",
}

TOTAL_CLUBES = sum(TAMANHOS_TIERS)


def pontos_previstos(tier_casa, tier_visitante):
    """Pontos que a regra prevê para (mandante, visitante) numa partida.

    - Mesmo tier: empate.
    - 1 ou 2 tiers de distância: vence o mandante.
      Exceção do tier 1 contra o tier 3: o tier 1 vence em casa e empata fora.
    - 3 ou mais tiers de distância: vence o melhor (menor tier), em casa ou fora.
    """
    distancia = abs(tier_casa - tier_visitante)

    if distancia == 0:
        return 1, 1
    if distancia == 2 and min(tier_casa, tier_visitante) == 1:
        return (3, 0) if tier_casa == 1 else (1, 1)
    if distancia <= 2:
        return 3, 0
    return (3, 0) if tier_casa < tier_visitante else (0, 3)


def pontos_reais(gols_pro, gols_contra):
    if gols_pro > gols_contra:
        return 3
    if gols_pro == gols_contra:
        return 1
    return 0


# ----------------------------------------------------------------------------------
# Consenso

def calcular_consenso(votos, clube_ids, nomes=None):
    """Tierlist do servidor a partir dos votos.

    votos: {user_id: {clube_id: tier}}
    Ordena os clubes pela média do tier (menor = melhor); desempate por mais votos
    em tiers melhores (tier 1, depois 2...) e, por fim, pelo nome. Depois fatia a
    lista nos tamanhos de TAMANHOS_TIERS.
    """
    nomes = nomes or {}
    contagem = {c: [0] * len(TAMANHOS_TIERS) for c in clube_ids}
    soma = defaultdict(int)
    qtd = defaultdict(int)

    for voto in votos.values():
        for clube_id, tier in voto.items():
            if clube_id not in contagem:
                continue
            contagem[clube_id][tier - 1] += 1
            soma[clube_id] += tier
            qtd[clube_id] += 1

    def media(clube_id):
        # Clube sem voto (ex.: entrou depois) fica no fim.
        return soma[clube_id] / qtd[clube_id] if qtd[clube_id] else len(TAMANHOS_TIERS) + 1

    ordenados = sorted(
        clube_ids,
        key=lambda c: (media(c), [-n for n in contagem[c]], nomes.get(c, str(c))),
    )

    resultado = []
    posicao = 0
    for tier, tamanho in enumerate(TAMANHOS_TIERS, start=1):
        for clube_id in ordenados[posicao:posicao + tamanho]:
            posicao += 1
            resultado.append({
                "clube_id": clube_id,
                "tier": tier,
                "media": round(media(clube_id), 2) if qtd[clube_id] else None,
                "posicao": posicao,
            })

    return resultado


# ----------------------------------------------------------------------------------
# Projeção

def tierlist_vigente(tierlists, partida_data):
    """Tierlist que valia na data da partida (a última fechada até ela).

    Partidas anteriores à primeira tierlist usam a primeira.
    tierlists: lista ordenada por fechada_em de {"fechada_em", "tiers": {clube_id: tier}}.
    """
    vigente = tierlists[0]
    for tierlist in tierlists:
        if tierlist["fechada_em"] <= partida_data:
            vigente = tierlist
        else:
            break
    return vigente


def completar_calendario(partidas):
    """Acrescenta os jogos que ainda não estão na base, sem data ("a definir").

    O Brasileirão é turno e returno: cada clube recebe cada adversário uma vez.
    Para projetar só importam adversário e mando, então os confrontos (casa, fora)
    que faltam viram jogos futuros com partida_id, rodada e data None. Quando o
    Cartola publica a rodada, o jogo real entra na base e substitui o virtual.
    """
    clube_ids = {p["clube_casa_id"] for p in partidas} | {p["clube_visitante_id"] for p in partidas}
    existentes = {(p["clube_casa_id"], p["clube_visitante_id"]) for p in partidas}

    virtuais = [
        {
            "partida_id": None,
            "rodada": None,
            "partida_data": None,
            "clube_casa_id": casa,
            "clube_visitante_id": visitante,
            "placar_casa": None,
            "placar_visitante": None,
        }
        for casa in sorted(clube_ids)
        for visitante in sorted(clube_ids)
        if casa != visitante and (casa, visitante) not in existentes
    ]

    return list(partidas) + virtuais


def calcular_projecao(partidas, tierlists):
    """Projeção de cada clube.

    partidas: dicts com partida_id, rodada, partida_data, clube_casa_id,
              clube_visitante_id, placar_casa, placar_visitante (None = não jogada).
    tierlists: ver tierlist_vigente; pode ser vazia (sem projeção, só realizado e simulação).

    Jogos disputados usam a tierlist vigente na data; jogos futuros, a mais recente.
    Os confrontos que faltam na base entram como jogos "a definir" (completar_calendario),
    então cada clube sempre tem turno e returno completos.
    Retorna {clube_id: {...}} com os totais e a lista de jogos em ordem de data
    (os sem data no fim).
    """
    tierlists = sorted(tierlists, key=lambda t: t["fechada_em"])
    atual = tierlists[-1] if tierlists else None

    clubes = defaultdict(lambda: {"jogos": []})

    ordem = lambda p: (p["partida_data"] is None, p["partida_data"] or "", p["partida_id"] or 0)

    for p in sorted(completar_calendario(partidas), key=ordem):
        jogado = p["placar_casa"] is not None and p["placar_visitante"] is not None

        tierlist = None
        if tierlists:
            tierlist = tierlist_vigente(tierlists, p["partida_data"] or "") if jogado else atual

        tiers = tierlist["tiers"] if tierlist else {}
        tier_casa = tiers.get(p["clube_casa_id"])
        tier_visitante = tiers.get(p["clube_visitante_id"])

        previsto = (None, None)
        if tier_casa and tier_visitante:
            previsto = pontos_previstos(tier_casa, tier_visitante)

        lados = (
            (p["clube_casa_id"], p["clube_visitante_id"], "C", p["placar_casa"], p["placar_visitante"], tier_casa, tier_visitante, previsto[0]),
            (p["clube_visitante_id"], p["clube_casa_id"], "F", p["placar_visitante"], p["placar_casa"], tier_visitante, tier_casa, previsto[1]),
        )

        for clube_id, adversario_id, mando, gols_pro, gols_contra, tier, tier_adversario, pts_previstos in lados:
            clubes[clube_id]["jogos"].append({
                "partida_id": p["partida_id"],
                "rodada": p["rodada"],
                "partida_data": p["partida_data"],
                "adversario_id": adversario_id,
                "mando": mando,
                "jogado": jogado,
                "a_definir": p["partida_id"] is None,
                "gols_pro": gols_pro if jogado else None,
                "gols_contra": gols_contra if jogado else None,
                "pontos": pontos_reais(gols_pro, gols_contra) if jogado else None,
                "previsto": pts_previstos,
                "tier": tier,
                "tier_adversario": tier_adversario,
            })

    resultado = {}
    for clube_id, dados in clubes.items():
        jogos = dados["jogos"]
        jogados = [j for j in jogos if j["jogado"]]
        futuros = [j for j in jogos if not j["jogado"]]

        pontos = sum(j["pontos"] for j in jogados)
        com_projecao = atual is not None and all(j["previsto"] is not None for j in jogos)

        projetado = sum(j["previsto"] for j in jogados) if com_projecao else None
        restante = sum(j["previsto"] for j in futuros) if com_projecao else None

        aproveitamento = pontos / (3 * len(jogados)) if jogados else None
        simulacao = round(pontos / len(jogados) * len(jogos), 1) if jogados else None

        resultado[clube_id] = {
            "clube_id": clube_id,
            "tier": atual["tiers"].get(clube_id) if atual else None,
            "total_jogos": len(jogos),
            "jogos_disputados": len(jogados),
            "pontos": pontos,
            "vitorias": sum(1 for j in jogados if j["pontos"] == 3),
            "empates": sum(1 for j in jogados if j["pontos"] == 1),
            "derrotas": sum(1 for j in jogados if j["pontos"] == 0),
            "gols_pro": sum(j["gols_pro"] for j in jogados),
            "gols_contra": sum(j["gols_contra"] for j in jogados),
            "saldo": sum(j["gols_pro"] - j["gols_contra"] for j in jogados),
            "aproveitamento": aproveitamento,
            "projetado_ate_agora": projetado,
            "diferenca": pontos - projetado if projetado is not None else None,
            "projecao_final": pontos + restante if restante is not None else None,
            "simulacao_final": simulacao,
            "jogos": jogos,
        }

    _definir_posicoes(resultado)
    return resultado


def _definir_posicoes(clubes):
    """Posição real (critérios do Brasileirão), projetada e simulada."""
    def desempate(c):
        return (-c["vitorias"], -c["saldo"], -c["gols_pro"])

    lista = list(clubes.values())

    for i, c in enumerate(sorted(lista, key=lambda c: (-c["pontos"], *desempate(c), c["clube_id"])), start=1):
        c["posicao"] = i

    for campo, destino in (("projecao_final", "posicao_projetada"), ("simulacao_final", "posicao_simulada")):
        if any(c[campo] is None for c in lista):
            for c in lista:
                c[destino] = None
            continue
        # Empate na projeção: mantém a ordem da tabela real.
        for i, c in enumerate(sorted(lista, key=lambda c: (-c[campo], c["posicao"])), start=1):
            c[destino] = i
