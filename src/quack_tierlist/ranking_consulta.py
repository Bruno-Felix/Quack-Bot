"""Leitura do Ranking da Tierlist, usada pelo bot e pelo site.

Só lê os bancos (somente leitura) e não grava nada. Os nomes são de quem exibe,
que ordena os empatados com ranking.ordenar_por_nome.
"""
from src.quack_bet import quack_banco
from src.quack_tierlist import tierlist_banco
from src.quack_tierlist.ranking import montar_ranking


def get_ranking_tierlist(temporada):
    """Ranking da Tierlist da temporada (formato em ranking.montar_ranking).

    Sem o banco da tierlist, ou antes de 2027, o estado é "sem_votacao". Erro do
    SQLite é propagado. Chamada bloqueante: use em asyncio.to_thread.
    """
    # Cada leitura fecha a sua conexão: os dois bancos nunca ficam abertos juntos.
    dados = tierlist_banco.get_dados_ranking(temporada)
    if not dados or not dados["votacoes"]:
        return montar_ranking([], [], [], None)

    status = quack_banco.get_status_por_confronto(temporada)
    clube_ids = [clube_id for clube_id, _, _ in tierlist_banco.get_clubes_temporada(temporada)]
    return montar_ranking(dados["votacoes"], dados["partidas"], clube_ids, status)
