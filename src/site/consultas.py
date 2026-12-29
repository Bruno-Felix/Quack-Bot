import re
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta

from src.quack_bet.quack_banco import calcular_pontos_por_acerto, horario_confirmado, temporada_do_jogo
from src.utils import bancos
from src.utils.clubes_br import get_clube, nome_clube

TABELAS_QUACK_BET = ("usuarios", "jogos", "palpites")

STATUS_NOMES = {
    0: "Cadastrado",
    1: "Postado",
    2: "Palpites encerrados",
    3: "Finalizado",
    4: "Arquivado",
}

# A Copa não tem jogos arquivados: o filtro e o seletor dela ficam em 0-3.
STATUS_NOMES_COPA = {k: v for k, v in STATUS_NOMES.items() if k <= 3}

TIPOS_RANKING = {
    "pontos": "u.pontos DESC, u.acertos DESC",
    "acertos": "u.acertos DESC, u.pontos DESC",
}

JOGOS_POR_RODADA = 10

EMOJI_ID =re.compile(r"<a?:\w+:(\d+)>")


def _abrir_somente_leitura(temporada):
    # Somente leitura: o site nunca escreve (nem cria) o banco do bot. Sem o
    # mode=ro, o SQLite criaria um arquivo vazio para uma temporada sem banco.
    return bancos.conectar_somente_leitura(bancos.caminho_brasileirao(temporada))


def get_db_connection(temporada):
    conn = _abrir_somente_leitura(temporada)
    conn.row_factory = sqlite3.Row
    return conn, conn.cursor()


def existe_banco(temporada):
    """True se o banco da temporada existe e tem as tabelas do Quack Bet."""
    try:
        conn = _abrir_somente_leitura(temporada)
    except sqlite3.OperationalError:
        return False

    try:
        marcas = ",".join("?" * len(TABELAS_QUACK_BET))
        tabelas = conn.execute(
            f"SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name IN ({marcas})",
            TABELAS_QUACK_BET,
        ).fetchone()[0]
    except sqlite3.DatabaseError:
        return False
    finally:
        conn.close()

    return tabelas == len(TABELAS_QUACK_BET)


def montar_clube(clube_id, temporada):
    """Clube com escudo, pelo cadastro da temporada (os IDs mudam de um ano para o outro)."""
    clube = get_clube(clube_id, temporada) or {}
    match = EMOJI_ID.match(clube.get("emoji", ""))

    return {
        "id": str(clube_id),
        "nome": nome_clube(clube_id, temporada),
        "abreviacao": clube.get("abreviacao", ""),
        "escudo": f"https://cdn.discordapp.com/emojis/{match.group(1)}.png" if match else None,
    }


def pontos_por_acertador(jogo):
    """Mesma regra de quack_banco.pontuar_usuarios (faixas de raridade da temporada do jogo)."""
    if jogo["status"] != 3:
        return 0

    contagem = {
        "1": jogo["palpites_clube_casa"],
        "E": jogo["palpites_empate"],
        "2": jogo["palpites_clube_visitante"],
    }
    return calcular_pontos_por_acerto(
        contagem.get(jogo["resultado"], 0), sum(contagem.values()), temporada_do_jogo(jogo["partida_data"])
    )


def montar_jogo(row):
    palpites = {
        "1": row["palpites_clube_casa"],
        "E": row["palpites_empate"],
        "2": row["palpites_clube_visitante"],
    }
    temporada = temporada_do_jogo(row["partida_data"])

    return {
        "id": row["id"],
        "partida_id": row["partida_id"],
        "partida_data": row["partida_data"],
        # Só o banco de 2027 tem a coluna, e ele pode ainda não ter sido atualizado pelo bot.
        "rodada": row["rodada"] if "rodada" in row.keys() else None,
        "status": row["status"],
        "status_nome": STATUS_NOMES.get(row["status"], str(row["status"])),
        "casa": montar_clube(row["clube_casa"], temporada),
        "visitante": montar_clube(row["clube_visitante"], temporada),
        "palpites": palpites,
        "total_palpites": sum(palpites.values()),
        "resultado": row["resultado"],
        "pontos": pontos_por_acertador(row),
    }


# ----------------------------------------------------------------------------------

def listar_jogos(temporada, status=None, clube_id=None):
    conn, cursor = get_db_connection(temporada)

    filtros, parametros = [], []
    if status is not None:
        filtros.append("status = ?")
        parametros.append(status)
    if clube_id:
        filtros.append("(clube_casa = ? OR clube_visitante = ?)")
        parametros += [str(clube_id), str(clube_id)]

    where = f"WHERE {' AND '.join(filtros)}" if filtros else ""

    cursor.execute(f"""
        SELECT * FROM jogos
        {where}
        ORDER BY partida_data DESC, id DESC
    """, parametros)

    jogos = [montar_jogo(row) for row in cursor.fetchall()]
    conn.close()
    return jogos


def listar_clubes(temporada):
    conn, cursor = get_db_connection(temporada)
    cursor.execute("SELECT clube_casa FROM jogos UNION SELECT clube_visitante FROM jogos")
    clubes = [montar_clube(row[0], temporada) for row in cursor.fetchall()]
    conn.close()
    return sorted(clubes, key=lambda c: c["nome"])


def get_jogo(temporada, partida_id):
    conn, cursor = get_db_connection(temporada)

    cursor.execute("SELECT * FROM jogos WHERE partida_id = ?", (partida_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return None

    jogo = montar_jogo(row)
    # Fora de montar_jogo: só a página e a API do jogo levam esta informação.
    jogo["horario_confirmado"] = horario_confirmado(
        temporada, row["status"], row["clube_casa"], row["clube_visitante"]
    )
    # Uso interno (leitura das reações); rotas.dados_jogo remove antes de exibir.
    jogo["message_id"] = row["message_id"]

    cursor.execute("""
        SELECT user_id, palpite FROM palpites
        WHERE jogo_id = ?
        ORDER BY palpite, user_id
    """, (row["id"],))
    jogo["lista_palpites"] = [
        {
            "user_id": p["user_id"],
            "palpite": p["palpite"],
            "acertou": jogo["status"] == 3 and p["palpite"] == jogo["resultado"],
        }
        for p in cursor.fetchall()
    ]

    conn.close()
    return jogo


def get_ranking(temporada, tipo="acertos"):
    """Retorna (ranking, total de jogos finalizados)."""
    ordem = TIPOS_RANKING.get(tipo, TIPOS_RANKING["acertos"])

    conn, cursor = get_db_connection(temporada)

    cursor.execute("SELECT COUNT(*) FROM jogos WHERE status IN (2, 3)")
    jogos_encerrados = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM jogos WHERE status = 3")
    jogos_finalizados = cursor.fetchone()[0]
    rodadas = jogos_finalizados / JOGOS_POR_RODADA

    cursor.execute(f"""
        SELECT u.id, u.pontos, u.acertos,
               (SELECT COUNT(*)
                  FROM palpites p JOIN jogos j ON j.id = p.jogo_id
                 WHERE p.user_id = u.id AND j.status = 3) AS palpites_finalizados,
               (SELECT COUNT(DISTINCT p.jogo_id)
                  FROM palpites p JOIN jogos j ON j.id = p.jogo_id
                 WHERE p.user_id = u.id AND j.status IN (2, 3)) AS jogos_palpitados
        FROM usuarios u
        ORDER BY {ordem}
    """)

    ranking = []
    for posicao, row in enumerate(cursor.fetchall(), start=1):
        finalizados = row["palpites_finalizados"]
        ranking.append({
            "posicao": posicao,
            "user_id": row["id"],
            "pontos": round(row["pontos"], 2),
            "acertos": row["acertos"],
            "palpites": finalizados,
            "taxa_acerto": row["acertos"] / finalizados if finalizados else 0,
            "acertos_por_rodada": row["acertos"] / rodadas if rodadas else 0,
            "participacao": row["jogos_palpitados"] / jogos_encerrados if jogos_encerrados else 0,
        })

    conn.close()
    return ranking, jogos_finalizados


def get_resumo_resultados(temporada):
    """Totais da temporada para o topo de /jogos (não mudam com os filtros)."""
    conn, cursor = get_db_connection(temporada)
    cursor.execute("""
        SELECT COUNT(*) AS total,
               COALESCE(SUM(status = 3), 0) AS com_resultado,
               COALESCE(SUM(status IN (0, 1, 2)), 0) AS em_andamento,
               COALESCE(SUM(status = 4), 0) AS arquivados
        FROM jogos
    """)
    row = cursor.fetchone()
    conn.close()
    return {chave: row[chave] for chave in ("total", "com_resultado", "em_andamento", "arquivados")}


def get_evolucao(temporada, user_ids, tipo="pontos"):
    """Pontos (ou acertos) acumulados por dia, recalculados a partir de jogos + palpites."""
    conn, cursor = get_db_connection(temporada)

    cursor.execute("SELECT * FROM jogos WHERE status = 3")
    pontos_jogo = {row["id"]: pontos_por_acertador(row) for row in cursor.fetchall()}

    cursor.execute("""
        SELECT j.id, substr(j.partida_data, 1, 10) AS dia, p.user_id
        FROM palpites p JOIN jogos j ON j.id = p.jogo_id
        WHERE j.status = 3 AND p.palpite = j.resultado
    """)
    ganhos = defaultdict(lambda: defaultdict(float))
    for row in cursor.fetchall():
        if row["user_id"] in user_ids:
            ganho = 1 if tipo == "acertos" else pontos_jogo.get(row["id"], 0)
            ganhos[row["dia"]][row["user_id"]] += ganho

    cursor.execute("""
        SELECT DISTINCT substr(partida_data, 1, 10) FROM jogos
        WHERE status = 3 ORDER BY 1
    """)
    dias = [row[0] for row in cursor.fetchall()]
    conn.close()

    acumulado = {user_id: 0.0 for user_id in user_ids}
    series = {user_id: [] for user_id in user_ids}
    for dia in dias:
        for user_id in user_ids:
            acumulado[user_id] += ganhos[dia].get(user_id, 0)
            series[user_id].append(round(acumulado[user_id], 2))

    return {"dias": dias, "series": series}


def get_jogador(temporada, user_id):
    conn, cursor = get_db_connection(temporada)

    cursor.execute("SELECT id, pontos, acertos FROM usuarios WHERE id = ?", (user_id,))
    usuario = cursor.fetchone()
    if not usuario:
        conn.close()
        return None

    cursor.execute("""
        SELECT j.*, p.palpite
        FROM palpites p JOIN jogos j ON j.id = p.jogo_id
        WHERE p.user_id = ?
        ORDER BY j.partida_data DESC, j.id DESC
    """, (user_id,))
    rows = cursor.fetchall()
    conn.close()

    historico = []
    perfil = Counter()
    times_apostados = Counter()
    palpites_por_jogo = Counter()

    for row in rows:
        jogo = montar_jogo(row)
        palpite = row["palpite"]
        finalizado = jogo["status"] == 3
        acertou = finalizado and palpite == jogo["resultado"]

        perfil[palpite] += 1
        palpites_por_jogo[jogo["id"]] += 1
        if palpite == "1":
            times_apostados[jogo["casa"]["id"]] += 1
        elif palpite == "2":
            times_apostados[jogo["visitante"]["id"]] += 1

        historico.append({
            "jogo": jogo,
            "palpite": palpite,
            "finalizado": finalizado,
            "acertou": acertou,
            "pontos_ganhos": jogo["pontos"] if acertou else 0,
        })

    finalizados = [h for h in historico if h["finalizado"]]
    acertos = [h for h in finalizados if h["acertou"]]
    maior_zebra = max(acertos, key=lambda h: h["pontos_ganhos"], default=None)

    # Sequência de jogos acertados, em ordem cronológica.
    # Um jogo conta como acertado se algum palpite do usuário nele estiver certo.
    acerto_por_jogo = {}
    for h in reversed(finalizados):
        jogo_id = h["jogo"]["id"]
        acerto_por_jogo[jogo_id] = acerto_por_jogo.get(jogo_id, False) or h["acertou"]

    melhor_sequencia = sequencia = 0
    for acertou in acerto_por_jogo.values():
        sequencia = sequencia + 1 if acertou else 0
        melhor_sequencia = max(melhor_sequencia, sequencia)

    return {
        "user_id": usuario["id"],
        "pontos": round(usuario["pontos"], 2),
        "acertos": usuario["acertos"],
        "palpites": len(finalizados),
        "taxa_acerto": usuario["acertos"] / len(finalizados) if finalizados else 0,
        "perfil": {chave: perfil.get(chave, 0) for chave in ("1", "E", "2")},
        "times_favoritos": [
            {"clube": montar_clube(clube_id, temporada), "vezes": vezes}
            for clube_id, vezes in times_apostados.most_common(3)
        ],
        "maior_zebra": maior_zebra,
        "melhor_sequencia": melhor_sequencia,
        "jogos_com_palpite_duplo": sum(1 for n in palpites_por_jogo.values() if n > 1),
        "historico": historico,
    }


# ----------------------------------------------------------------------------------
# Liderança

CORES_LIDERES = ["#5b8ff0", "#f08a52", "#e8a400", "#9b6be0", "#1aa3a3", "#d6408f", "#6b8e23", "#c23b3b"]


def get_liderancas(temporada, tipo="acertos", hoje=None):
    """Quem esteve na liderança e por quantos dias, a partir do placar acumulado
    por dia de jogo (mesma base do gráfico de evolução).

    Um dia de jogo define o(s) líder(es) até a véspera do próximo dia de jogo; o
    último trecho vai até `hoje`. Em empate, o dia conta para todos os empatados.
    Um período é um trecho seguido na frente, sozinho ou empatado.
    """
    hoje = hoje or date.today()
    conn, cursor = get_db_connection(temporada)

    cursor.execute("SELECT * FROM jogos WHERE status = 3")
    jogos = {row["id"]: row for row in cursor.fetchall()}

    cursor.execute("""
        SELECT p.user_id, j.id
        FROM palpites p JOIN jogos j ON j.id = p.jogo_id
        WHERE j.status = 3 AND p.palpite = j.resultado
    """)
    acertos = cursor.fetchall()
    conn.close()

    if not jogos:
        return None

    ganhos = defaultdict(lambda: defaultdict(float))
    for row in acertos:
        jogo = jogos[row["id"]]
        ganho = 1 if tipo == "acertos" else pontos_por_acertador(jogo)
        ganhos[jogo["partida_data"][:10]][row["user_id"]] += ganho

    # Trechos: cada mudança no conjunto de líderes abre um trecho novo.
    acumulado = defaultdict(float)
    trechos = []
    for dia in sorted({j["partida_data"][:10] for j in jogos.values()}):
        for user_id, ganho in ganhos[dia].items():
            acumulado[user_id] += ganho

        maior = max(acumulado.values(), default=0)
        if maior <= 0:
            continue

        lideres = frozenset(u for u, v in acumulado.items() if abs(v - maior) < 1e-6)
        if trechos and trechos[-1]["lideres"] == lideres:
            continue
        trechos.append({"inicio": date.fromisoformat(dia), "lideres": lideres})

    if not trechos:
        return None

    for i, trecho in enumerate(trechos):
        proximo = trechos[i + 1]["inicio"] if i + 1 < len(trechos) else hoje + timedelta(days=1)
        trecho["fim"] = max(proximo - timedelta(days=1), trecho["inicio"])
        trecho["dias"] = (trecho["fim"] - trecho["inicio"]).days + 1

    inicio, fim = trechos[0]["inicio"], trechos[-1]["fim"]
    total_dias = (fim - inicio).days + 1

    # Períodos por jogador: trechos seguidos em que ele está entre os líderes.
    periodos = defaultdict(list)
    sozinho = set()
    for i, trecho in enumerate(trechos):
        for user_id in trecho["lideres"]:
            continua = i > 0 and user_id in trechos[i - 1]["lideres"]
            if continua:
                periodos[user_id][-1]["fim"] = trecho["fim"]
                periodos[user_id][-1]["dias"] += trecho["dias"]
            else:
                periodos[user_id].append({"inicio": trecho["inicio"], "fim": trecho["fim"], "dias": trecho["dias"]})
        if len(trecho["lideres"]) == 1:
            sozinho |= trecho["lideres"]

    jogadores = []
    for user_id, lista in periodos.items():
        maior_periodo = max(p["dias"] for p in lista)
        jogadores.append({
            "user_id": user_id,
            "dias": sum(p["dias"] for p in lista),
            "fracao": sum(p["dias"] for p in lista) / total_dias,
            "vezes": len(lista),
            "liderou_sozinho": user_id in sozinho,
            "periodos": [
                {**p, "maior": p["dias"] == maior_periodo, "atual": p["fim"] == fim}
                for p in lista
            ],
        })
    jogadores.sort(key=lambda j: (-j["dias"], -j["vezes"]))

    cores = {}
    for jogador in jogadores:
        if jogador["liderou_sozinho"]:
            cores[jogador["user_id"]] = CORES_LIDERES[len(cores) % len(CORES_LIDERES)]
        jogador["cor"] = cores.get(jogador["user_id"])

    atuais = trechos[-1]["lideres"]
    maior = max(
        ((j["user_id"], p) for j in jogadores for p in j["periodos"]),
        key=lambda item: (item[1]["dias"], item[1]["fim"]),
    )

    # Marcas do início de cada mês na linha do tempo.
    meses = []
    marca = date(inicio.year, inicio.month, 1)
    while True:
        marca = date(marca.year + marca.month // 12, marca.month % 12 + 1, 1)
        if marca > fim:
            break
        meses.append({"data": marca, "posicao": (marca - inicio).days / total_dias})

    return {
        "inicio": inicio,
        "fim": fim,
        "total_dias": total_dias,
        "trocas": len(trechos) - 1,
        "jogadores": [j for j in jogadores if j["liderou_sozinho"]],
        "so_empatados": sum(1 for j in jogadores if not j["liderou_sozinho"]),
        "todos": jogadores,
        "atual": {
            "user_ids": sorted(atuais),
            "periodo": next(
                p for j in jogadores if j["user_id"] in atuais for p in j["periodos"] if p["atual"]
            ) if len(atuais) == 1 else {"inicio": trechos[-1]["inicio"], "fim": fim, "dias": trechos[-1]["dias"]},
        },
        "maior_periodo": {"user_id": maior[0], **maior[1]},
        "trechos": [
            {
                "inicio": t["inicio"], "fim": t["fim"], "dias": t["dias"],
                "user_ids": sorted(t["lideres"]),
                "cor": cores.get(next(iter(t["lideres"]))) if len(t["lideres"]) == 1 else None,
                "fracao": t["dias"] / total_dias,
            }
            for t in trechos
        ],
        "meses": meses,
    }
