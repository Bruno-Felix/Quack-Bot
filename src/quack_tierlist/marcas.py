"""Marcas de acerto do voto de cada pessoa numa votação fechada da tierlist.

Funções puras (sem banco nem Discord), usadas pelo bot e pelo site.

Cada time do voto pode receber duas marcas:
- verde: o tier do voto é o tier do time na tabela atual;
- marca fixa da votação: amarela (tier na tabela do fechamento) ou, se no
  fechamento ainda não havia tabela, azul (tier da tierlist do servidor).

A tabela só existe quando os 20 times têm ao menos um jogo que conta.
"""
from datetime import datetime, timedelta

from src.quack_tierlist.projecao import TAMANHOS_TIERS, TOTAL_CLUBES, calcular_projecao

PRIMEIRA_TEMPORADA_VOTOS = 2027
# O banco não guarda a hora do término: o jogo é dado por encerrado este tempo após o início.
DURACAO_JOGO = timedelta(hours=2, minutes=30)

VERDE = "verde"
AMARELO = "amarelo"
AZUL = "azul"

SIMBOLOS_MARCAS = {VERDE: "🟢", AMARELO: "🟡", AZUL: "🔵"}
ROTULOS_MARCAS = {VERDE: "agora", AMARELO: "no fechamento", AZUL: "igual ao servidor"}


def tier_da_posicao(posicao):
    """Tier correspondente à posição na tabela (1 a TOTAL_CLUBES)."""
    ultima_posicao = 0
    for tier, tamanho in enumerate(TAMANHOS_TIERS, start=1):
        ultima_posicao += tamanho
        if 1 <= posicao <= ultima_posicao:
            return tier
    raise ValueError(f"Posição fora da tabela: {posicao}")


def _tem_placar(partida):
    return partida["placar_casa"] is not None and partida["placar_visitante"] is not None


def jogos_encerrados(partidas, momento):
    """Jogos com placar que começaram pelo menos DURACAO_JOGO antes do momento.

    momento e partida_data: "YYYY-MM-DD HH:MM:SS" (horário de Brasília).
    """
    limite = (datetime.fromisoformat(momento) - DURACAO_JOGO).strftime("%Y-%m-%d %H:%M:%S")
    return [
        p for p in partidas
        if _tem_placar(p) and p["partida_data"] and p["partida_data"] <= limite
    ]


def tiers_da_tabela(partidas):
    """{clube_id: tier} pela posição na tabela formada pelos jogos com placar.

    None enquanto a tabela não existe (menos ou mais que TOTAL_CLUBES times com jogo).
    """
    com_placar = [p for p in partidas if _tem_placar(p)]
    clubes = calcular_projecao(com_placar, [])
    if len(clubes) != TOTAL_CLUBES:
        return None
    return {clube_id: tier_da_posicao(c["posicao"]) for clube_id, c in clubes.items()}


def calcular_marcas(votos, tiers_servidor, partidas, fechada_em):
    """Marcas, placares e posições de todas as pessoas de uma votação fechada.

    votos: {user_id: {clube_id: tier}}
    tiers_servidor: {clube_id: tier} da tierlist do servidor nessa votação
    partidas: todos os jogos da temporada (ver projecao.calcular_projecao)

    Retorna:
        {
            "marca_fixa": AMARELO ou AZUL,
            "tem_verde": bool,
            "pessoas": {user_id: {
                "user_id": user_id,
                "clubes": {clube_id: {"tier": int, "verde": bool, "fixa": bool}},
                "acertos_verdes": int, ou None sem verde,
                "acertos_fixos": int,
                "posicao": int,
            }},
        }

    "pessoas" vem na ordem do ranking: verde primeiro e marca fixa no desempate.
    Quem empata nos dois divide a posição (1, 2, 2, 4); a ordem entre os empatados
    (alfabética) é de quem exibe, que conhece os nomes.
    """
    tiers_atuais = tiers_da_tabela(partidas)
    tiers_fechamento = tiers_da_tabela(jogos_encerrados(partidas, fechada_em))

    tem_verde = tiers_atuais is not None
    marca_fixa = AMARELO if tiers_fechamento else AZUL
    tiers_fixos = tiers_fechamento or tiers_servidor

    pessoas = []
    for user_id, voto in votos.items():
        clubes = {
            clube_id: {
                "tier": tier,
                "verde": tem_verde and tiers_atuais.get(clube_id) == tier,
                "fixa": tiers_fixos.get(clube_id) == tier,
            }
            for clube_id, tier in voto.items()
        }
        pessoas.append({
            "user_id": user_id,
            "clubes": clubes,
            "acertos_verdes": sum(c["verde"] for c in clubes.values()) if tem_verde else None,
            "acertos_fixos": sum(c["fixa"] for c in clubes.values()),
        })

    return {
        "marca_fixa": marca_fixa,
        "tem_verde": tem_verde,
        "pessoas": {p["user_id"]: p for p in _classificar(pessoas)},
    }


def _classificar(pessoas):
    """Ordena pelo ranking e preenche "posicao" (empatados dividem a posição)."""
    def placar(pessoa):
        return (pessoa["acertos_verdes"] or 0, pessoa["acertos_fixos"])

    ordenadas = sorted(pessoas, key=placar, reverse=True)
    anterior = None
    for indice, pessoa in enumerate(ordenadas, start=1):
        empatou = anterior is not None and placar(pessoa) == placar(anterior)
        pessoa["posicao"] = anterior["posicao"] if empatou else indice
        anterior = pessoa
    return ordenadas
