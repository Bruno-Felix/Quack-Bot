"""Ranking da Tierlist: acertos de tier somados por ciclo de votação.

Funções puras (sem banco nem Discord), usadas pelo bot e pelo site.

O ciclo N compara a votação N com a tabela no fechamento da votação N+1; o último,
com a tabela atual. Com a temporada encerrada, soma também o "início x fim": a
primeira votação contra a tabela final.
"""
from src.quack_bet.quack_banco import STATUS_ARQUIVADO, STATUS_FINALIZADO
from src.quack_tierlist.marcas import jogos_encerrados, tiers_da_tabela
from src.quack_tierlist.projecao import TAMANHOS_TIERS, TOTAL_CLUBES
from src.utils.texto import chave_alfabetica

SEM_VOTACAO = "sem_votacao"
AGUARDANDO_TIMES = "aguardando_times"
EM_ANDAMENTO = "em_andamento"
ENCERRADA = "encerrada"

TERMINADO = "terminado"
PARCIAL = "parcial"
SEM_TABELA = "sem_tabela"

# Confrontos que podem faltar no Quack Bet (adiados e apagados) sem segurar o encerramento.
LIMITE_FORA_DO_QUACK_BET = 10

_TIERS_EM_ORDEM = [tier for tier, tamanho in enumerate(TAMANHOS_TIERS, start=1) for _ in range(tamanho)]
# Voto ao contrário da tabela: o maior erro possível, usado em quem não votou.
ERRO_MAXIMO = sum(abs(a - b) for a, b in zip(_TIERS_EM_ORDEM, reversed(_TIERS_EM_ORDEM)))


def montar_ranking(votacoes, partidas, clube_ids, status_quack_bet):
    """Ranking da Tierlist, sem nomes.

    votacoes: votações fechadas, da mais antiga para a mais nova:
        [{"votacao_id", "rodada_referencia", "fechada_em", "votos": {user_id: {clube_id: tier}}}]
    partidas: jogos da temporada (ver projecao.calcular_projecao)
    clube_ids: os clubes do cadastro da temporada
    status_quack_bet: {(casa_id, visitante_id): [status, ...]}, ou None sem banco do Quack Bet

    Retorna:
        {
            "estado": SEM_VOTACAO, AGUARDANDO_TIMES, EM_ANDAMENTO ou ENCERRADA,
            "maximo": int,
            "jogos_sem_placar": int (só quando é o que falta para encerrar; senão 0),
            "destaques": None antes do encerramento, ou {
                "maior_soma": {"user_ids": [...], "acertos": int, "maximo": int},
                "melhor_previsao": {"user_ids": [...], "acertos": int, "maximo": int},
            },
            "ciclos": [{"votacao_id", "rodada_referencia", "fechada_em", "situacao"}],
            "inicio_fim": None sem votação, ou {"votacao_id", "somado": bool},
            "ranking": [{
                "posicao": int, "user_id": str, "total": int, "erro": int,
                "ciclos": [{"votacao_id", "votou": bool, "acertos", "erro"}],
                "inicio_fim": {"votou": bool, "acertos": int, "erro": int},
                "ultima_votacao_id": int,
            }],
        }

    "ciclos" (os gerais e os de cada pessoa) seguem a ordem das votações; num ciclo
    SEM_TABELA, "acertos" e "erro" são None. Empatados em total e erro dividem a
    posição; a ordem alfabética entre eles é de ordenar_por_nome.
    """
    if not votacoes:
        return _resultado(SEM_VOTACAO)

    tabela_atual = _tabela(partidas, clube_ids)
    encerrada, jogos_sem_placar = False, 0
    if tabela_atual:
        encerrada, jogos_sem_placar = _situacao_temporada(partidas, clube_ids, status_quack_bet)

    tabelas = [
        _tabela(jogos_encerrados(partidas, seguinte["fechada_em"]), clube_ids)
        for seguinte in votacoes[1:]
    ]
    tabelas.append(tabela_atual)
    ciclos = _montar_ciclos(votacoes, tabelas, encerrada)
    primeira = votacoes[0]
    inicio_fim = {"votacao_id": primeira["votacao_id"], "somado": encerrada}

    if not tabela_atual:
        return _resultado(AGUARDANDO_TIMES, ciclos=ciclos, inicio_fim=inicio_fim)

    maximo = TOTAL_CLUBES * (sum(tabela is not None for tabela in tabelas) + encerrada)
    user_ids = sorted({user_id for votacao in votacoes for user_id in votacao["votos"]})
    pessoas = _classificar([
        _montar_pessoa(user_id, votacoes, tabelas, encerrada) for user_id in user_ids
    ])

    return _resultado(
        ENCERRADA if encerrada else EM_ANDAMENTO,
        maximo=maximo,
        jogos_sem_placar=jogos_sem_placar,
        destaques=_montar_destaques(pessoas, maximo) if encerrada else None,
        ciclos=ciclos,
        inicio_fim=inicio_fim,
        ranking=pessoas,
    )


def ordenar_por_nome(resultado, nomes):
    """Cópia do resultado com os empatados (ranking e destaques) em ordem alfabética.

    Única ordem do comando e do site. nomes: {user_id: nome} de todos do ranking.
    O resultado recebido não é alterado.
    """
    ranking = sorted(
        resultado["ranking"],
        key=lambda p: (p["posicao"], chave_alfabetica(nomes[p["user_id"]])),
    )

    destaques = resultado["destaques"]
    if destaques:
        destaques = {
            categoria: {**destaque, "user_ids": sorted(destaque["user_ids"], key=lambda u: chave_alfabetica(nomes[u]))}
            for categoria, destaque in destaques.items()
        }

    return {**resultado, "ranking": ranking, "destaques": destaques}


def _resultado(estado, maximo=0, jogos_sem_placar=0, destaques=None, ciclos=None, inicio_fim=None, ranking=None):
    return {
        "estado": estado,
        "maximo": maximo,
        "jogos_sem_placar": jogos_sem_placar,
        "destaques": destaques,
        "ciclos": ciclos or [],
        "inicio_fim": inicio_fim,
        "ranking": ranking or [],
    }


def _tabela(partidas, clube_ids):
    """{clube_id: tier}, ou None enquanto algum clube do cadastro não tiver jogo com placar."""
    tiers = tiers_da_tabela(partidas)
    return tiers if tiers and set(tiers) == set(clube_ids) else None


def _situacao_temporada(partidas, clube_ids, status_quack_bet):
    """(temporada encerrada, jogos finalizados sem placar que impedem o encerramento).

    Encerrada quando todo confronto do turno e returno está finalizado ou arquivado no
    Quack Bet (até LIMITE_FORA_DO_QUACK_BET podem estar fora dele) e todo finalizado
    tem placar na tierlist.
    """
    if not status_quack_bet:
        return False, 0

    com_placar = {
        (p["clube_casa_id"], p["clube_visitante_id"])
        for p in partidas
        if p["placar_casa"] is not None and p["placar_visitante"] is not None
    }

    fora, sem_placar = 0, 0
    for casa in clube_ids:
        for visitante in clube_ids:
            if casa == visitante:
                continue
            status = status_quack_bet.get((casa, visitante))
            if not status:
                fora += 1
                continue
            if any(s not in (STATUS_FINALIZADO, STATUS_ARQUIVADO) for s in status):
                return False, 0
            if STATUS_FINALIZADO in status and (casa, visitante) not in com_placar:
                sem_placar += 1

    if fora > LIMITE_FORA_DO_QUACK_BET:
        return False, 0
    return sem_placar == 0, sem_placar


def _montar_ciclos(votacoes, tabelas, encerrada):
    ciclos = []
    for indice, (votacao, tabela) in enumerate(zip(votacoes, tabelas)):
        ultimo = indice == len(votacoes) - 1
        if not tabela:
            situacao = SEM_TABELA
        elif ultimo and not encerrada:
            situacao = PARCIAL
        else:
            situacao = TERMINADO

        ciclos.append({
            "votacao_id": votacao["votacao_id"],
            "rodada_referencia": votacao["rodada_referencia"],
            "fechada_em": votacao["fechada_em"],
            "situacao": situacao,
        })
    return ciclos


def _avaliar(voto, tabela):
    """Acertos e erro de um voto ({clube_id: tier} ou None) contra a tabela."""
    if not voto:
        return {"votou": False, "acertos": 0, "erro": ERRO_MAXIMO}

    diferencas = [abs(tier - tabela[clube_id]) for clube_id, tier in voto.items() if clube_id in tabela]
    return {"votou": True, "acertos": diferencas.count(0), "erro": sum(diferencas)}


def _montar_pessoa(user_id, votacoes, tabelas, encerrada):
    ciclos = []
    for votacao, tabela in zip(votacoes, tabelas):
        voto = votacao["votos"].get(user_id)
        if tabela:
            avaliacao = _avaliar(voto, tabela)
        else:
            avaliacao = {"votou": voto is not None, "acertos": None, "erro": None}
        ciclos.append({"votacao_id": votacao["votacao_id"], **avaliacao})

    # A tabela atual é a última da lista.
    inicio_fim = _avaliar(votacoes[0]["votos"].get(user_id), tabelas[-1])

    somados = [c for c in ciclos if c["acertos"] is not None]
    if encerrada:
        somados.append(inicio_fim)

    return {
        "user_id": user_id,
        "total": sum(s["acertos"] for s in somados),
        "erro": sum(s["erro"] for s in somados),
        "ciclos": ciclos,
        "inicio_fim": inicio_fim,
        "ultima_votacao_id": next(v["votacao_id"] for v in reversed(votacoes) if user_id in v["votos"]),
    }


def _classificar(pessoas):
    """Ordena por total (maior) e erro (menor) e preenche "posicao" (empatados dividem)."""
    def chave(pessoa):
        return (-pessoa["total"], pessoa["erro"])

    ordenadas = sorted(pessoas, key=chave)
    anterior = None
    for indice, pessoa in enumerate(ordenadas, start=1):
        empatou = anterior is not None and chave(pessoa) == chave(anterior)
        pessoa["posicao"] = anterior["posicao"] if empatou else indice
        anterior = pessoa
    return ordenadas


def _montar_destaques(pessoas, maximo):
    """Maior soma e melhor previsão inicial (só entre quem votou na primeira votação)."""
    def previsao(pessoa):
        return (pessoa["inicio_fim"]["acertos"], -pessoa["inicio_fim"]["erro"])

    lideres = [p for p in pessoas if p["posicao"] == 1]
    votaram = [p for p in pessoas if p["inicio_fim"]["votou"]]
    melhor = max(map(previsao, votaram), default=None)
    previram = [p for p in votaram if previsao(p) == melhor]

    return {
        "maior_soma": {
            "user_ids": [p["user_id"] for p in lideres],
            "acertos": lideres[0]["total"] if lideres else 0,
            "maximo": maximo,
        },
        "melhor_previsao": {
            "user_ids": [p["user_id"] for p in previram],
            "acertos": melhor[0] if melhor else 0,
            "maximo": TOTAL_CLUBES,
        },
    }
