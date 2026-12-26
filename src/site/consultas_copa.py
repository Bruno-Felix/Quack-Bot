"""Consultas do site para o Quack Bet da Copa do Mundo (banco da Copa, somente leitura)."""
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from src.site.consultas import STATUS_NOMES_COPA as STATUS_NOMES
from src.utils import bancos

CLASSIFICACAO_PATH = Path(__file__).resolve().parents[2] / "static" / "quack_bet" / "classificacao_grupos_copa.json"

# Pontos por acerto em cada rodada. Não estão no banco: o valor foi mudando no
# código ao longo da Copa, e estes são os que batem com usuarios.pontos.
PONTOS_POR_RODADA = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3, 8: 3}

GRUPOS = [chr(c) for c in range(ord("A"), ord("L") + 1)]
FASES = {
    **{grupo: f"Grupo {grupo}" for grupo in GRUPOS},
    "16avos": "16 avos de final",
    "oitavas": "Oitavas de final",
    "quartas": "Quartas de final",
    "semi": "Semifinal",
    "final": "Final",
}

LIMITES_APOSTA = {"lideres": 4, "classificados": 8, "lanternas": 4}

# Imagem da bandeira: o Windows não desenha emojis de bandeira (mostra as letras).
URL_BANDEIRA = "https://flagcdn.com/{codigo}.svg"
INDICADOR_A = 0x1F1E6   # 🇦 (letras regionais: 🇧🇷 = B + R)
TAG_A = 0xE0061         # tag "a" (bandeiras de subdivisão: 🏴 + g b e n g + fim)
TAG_FIM = 0xE007F


def get_db_connection():
    # Somente leitura: o site nunca escreve no banco do bot.
    conn = bancos.conectar_somente_leitura(bancos.CAMINHO_COPA)
    conn.row_factory = sqlite3.Row
    return conn, conn.cursor()


def data_iso(data, hora):
    """'dd/mm/YYYY' + 'HH:MM' → 'YYYY-MM-DD HH:MM:SS' (mesmo formato do Brasileirão)."""
    try:
        return datetime.strptime(f"{data} {hora or '00:00'}", "%d/%m/%Y %H:%M").strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return ""


def codigo_bandeira(emoji):
    """Emoji de bandeira → código do flagcdn ('🇧🇷' → 'br', Inglaterra → 'gb-eng').

    Retorna None se o emoji não for uma bandeira reconhecida.
    """
    pontos = [ord(c) for c in emoji or ""]

    if len(pontos) == 2 and all(INDICADOR_A <= p < INDICADOR_A + 26 for p in pontos):
        return "".join(chr(p - INDICADOR_A + ord("a")) for p in pontos)

    if len(pontos) > 3 and pontos[0] == 0x1F3F4 and pontos[-1] == TAG_FIM:
        tags = pontos[1:-1]
        if all(TAG_A <= p < TAG_A + 26 for p in tags):
            texto = "".join(chr(p - TAG_A + ord("a")) for p in tags)
            return f"{texto[:2]}-{texto[2:]}"   # 'gbeng' → 'gb-eng'

    return None


def montar_selecao(selecoes, selecao_id):
    selecao = selecoes.get(str(selecao_id))
    if not selecao:
        return {"id": str(selecao_id), "nome": f"Seleção {selecao_id}", "abreviacao": "", "escudo": None, "bandeira": ""}

    codigo = codigo_bandeira(selecao["bandeira"])

    return {
        "id": str(selecao["id"]),
        "nome": selecao["nome"],
        "abreviacao": "",
        "escudo": URL_BANDEIRA.format(codigo=codigo) if codigo else None,
        "bandeira": selecao["bandeira"] or "",
        "grupo": selecao["grupo_id"],
    }


def get_selecoes(cursor):
    cursor.execute("SELECT id, nome, grupo_id, bandeira FROM selecoes")
    return {str(row["id"]): dict(row) for row in cursor.fetchall()}


def carregar_jogos(cursor):
    """Todos os jogos visíveis, montados e em ordem cronológica.

    Jogos cadastrados que nunca foram postados (status 0 sem message_id) ficam de
    fora: no banco há cópias das oitavas criadas por uma recarga do JSON.
    """
    selecoes = get_selecoes(cursor)
    cursor.execute("SELECT * FROM jogos WHERE NOT (status = 0 AND message_id IS NULL)")

    jogos = []
    for row in cursor.fetchall():
        palpites = {
            "1": row["palpites_selecao_mandante"] or 0,
            "E": row["palpites_empate"] or 0,
            "2": row["palpites_selecao_visitante"] or 0,
        }
        rodada = int(row["rodada_id"]) if str(row["rodada_id"]).isdigit() else 0
        fase = row["grupo_id"]

        jogos.append({
            "id": row["id"],
            "partida_id": row["partida_id"],
            "url": f"/copa/jogo/{row['partida_id']}",
            "partida_data": data_iso(row["partida_data"], row["partida_hora"]),
            "status": row["status"],
            "status_nome": STATUS_NOMES.get(row["status"], str(row["status"])),
            "casa": montar_selecao(selecoes, row["selecao_mandante_id"]),
            "visitante": montar_selecao(selecoes, row["selecao_visitante_id"]),
            "palpites": palpites,
            "total_palpites": sum(palpites.values()),
            "resultado": row["resultado"],
            "rodada": rodada,
            "fase": fase,
            "fase_nome": FASES.get(fase, fase),
            "pontos": PONTOS_POR_RODADA.get(rodada, 0) if row["status"] == 3 else 0,
            "message_id": row["message_id"],
        })

    jogos.sort(key=lambda j: (j["partida_data"], j["id"]))

    # A fase "final" tem dois jogos: a disputa de 3º lugar acontece antes da final.
    finais = [j for j in jogos if j["fase"] == "final"]
    if len(finais) == 2:
        finais[0]["fase_nome"] = "Disputa de 3º lugar"

    return jogos


def sem_message_id(jogo):
    return {k: v for k, v in jogo.items() if k != "message_id"}


# ----------------------------------------------------------------------------------

def listar_jogos(status=None, fase=None, selecao_id=None):
    conn, cursor = get_db_connection()
    jogos = carregar_jogos(cursor)
    conn.close()

    if status is not None:
        jogos = [j for j in jogos if j["status"] == status]
    if fase:
        jogos = [j for j in jogos if j["fase"] == fase]
    if selecao_id:
        jogos = [j for j in jogos if selecao_id in (j["casa"]["id"], j["visitante"]["id"])]

    # Mais recentes primeiro, como no Brasileirão.
    return [sem_message_id(j) for j in reversed(jogos)]


def listar_filtros():
    """Fases e seleções que aparecem nos jogos visíveis (para os filtros)."""
    conn, cursor = get_db_connection()
    jogos = carregar_jogos(cursor)
    conn.close()

    fases_presentes = {j["fase"] for j in jogos}
    selecoes = {}
    for jogo in jogos:
        for lado in ("casa", "visitante"):
            selecoes[jogo[lado]["id"]] = jogo[lado]

    return {
        "fases": [(fase, nome) for fase, nome in FASES.items() if fase in fases_presentes],
        "selecoes": sorted(selecoes.values(), key=lambda s: s["nome"]),
    }


def get_jogo(partida_id):
    conn, cursor = get_db_connection()
    jogos = carregar_jogos(cursor)
    jogo = next((j for j in jogos if j["partida_id"] == partida_id), None)

    if not jogo:
        conn.close()
        return None

    cursor.execute("""
        SELECT user_id, palpite FROM palpites
        WHERE jogo_id = ?
        ORDER BY palpite, user_id
    """, (jogo["id"],))
    # message_id fica para a leitura das reações; rotas remove antes de exibir.
    jogo = dict(jogo)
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


def _acertos_por_usuario(cursor, jogos_por_id):
    """Para cada usuário: acertos, palpites em jogos finalizados e jogos palpitados (encerrados)."""
    cursor.execute("SELECT user_id, jogo_id, palpite FROM palpites")

    acertos = Counter()
    finalizados = Counter()
    palpitados = defaultdict(set)
    for row in cursor.fetchall():
        jogo = jogos_por_id.get(row["jogo_id"])
        if not jogo:
            continue
        if jogo["status"] in (2, 3):
            palpitados[row["user_id"]].add(jogo["id"])
        if jogo["status"] == 3:
            finalizados[row["user_id"]] += 1
            if row["palpite"] == jogo["resultado"]:
                acertos[row["user_id"]] += 1

    return acertos, finalizados, palpitados


def get_ranking():
    """Retorna (ranking, total de jogos finalizados). Ordem oficial: pontos, depois acertos."""
    conn, cursor = get_db_connection()
    jogos = carregar_jogos(cursor)
    jogos_por_id = {j["id"]: j for j in jogos}
    acertos, finalizados, palpitados = _acertos_por_usuario(cursor, jogos_por_id)

    cursor.execute("SELECT id, pontos FROM usuarios")
    usuarios = cursor.fetchall()
    conn.close()

    jogos_encerrados = sum(1 for j in jogos if j["status"] in (2, 3))
    jogos_finalizados = sum(1 for j in jogos if j["status"] == 3)

    linhas = sorted(
        usuarios,
        key=lambda u: (-(u["pontos"] or 0), -acertos[u["id"]], u["id"]),
    )

    ranking = []
    for posicao, row in enumerate(linhas, start=1):
        user_id = row["id"]
        total = finalizados[user_id]
        ranking.append({
            "posicao": posicao,
            "user_id": user_id,
            "pontos": row["pontos"] or 0,
            "acertos": acertos[user_id],
            "palpites": total,
            "taxa_acerto": acertos[user_id] / total if total else 0,
            "participacao": len(palpitados[user_id]) / jogos_encerrados if jogos_encerrados else 0,
        })

    return ranking, jogos_finalizados


def get_evolucao(user_ids):
    """Pontos acumulados por dia de jogo, recalculados com PONTOS_POR_RODADA."""
    conn, cursor = get_db_connection()
    jogos = {j["id"]: j for j in carregar_jogos(cursor) if j["status"] == 3}
    cursor.execute("SELECT user_id, jogo_id, palpite FROM palpites")
    palpites = cursor.fetchall()
    conn.close()

    ganhos = defaultdict(lambda: defaultdict(float))
    for row in palpites:
        jogo = jogos.get(row["jogo_id"])
        if jogo and row["user_id"] in user_ids and row["palpite"] == jogo["resultado"]:
            ganhos[jogo["partida_data"][:10]][row["user_id"]] += jogo["pontos"]

    dias = sorted({j["partida_data"][:10] for j in jogos.values()})
    acumulado = {user_id: 0.0 for user_id in user_ids}
    series = {user_id: [] for user_id in user_ids}
    for dia in dias:
        for user_id in user_ids:
            acumulado[user_id] += ganhos[dia].get(user_id, 0)
            series[user_id].append(acumulado[user_id])

    return {"dias": dias, "series": series}


def get_jogador(user_id):
    conn, cursor = get_db_connection()

    cursor.execute("SELECT id, pontos FROM usuarios WHERE id = ?", (user_id,))
    usuario = cursor.fetchone()
    if not usuario:
        conn.close()
        return None

    jogos_por_id = {j["id"]: j for j in carregar_jogos(cursor)}
    cursor.execute("SELECT jogo_id, palpite FROM palpites WHERE user_id = ?", (user_id,))
    rows = cursor.fetchall()
    conn.close()

    historico = []
    perfil = Counter()
    selecoes_apostadas = Counter()
    palpites_por_jogo = Counter()

    for row in rows:
        jogo = jogos_por_id.get(row["jogo_id"])
        if not jogo:
            continue
        palpite = row["palpite"]
        finalizado = jogo["status"] == 3
        acertou = finalizado and palpite == jogo["resultado"]

        perfil[palpite] += 1
        palpites_por_jogo[jogo["id"]] += 1
        if palpite == "1":
            selecoes_apostadas[jogo["casa"]["id"]] += 1
        elif palpite == "2":
            selecoes_apostadas[jogo["visitante"]["id"]] += 1

        historico.append({
            "jogo": sem_message_id(jogo),
            "palpite": palpite,
            "finalizado": finalizado,
            "acertou": acertou,
            "pontos_ganhos": jogo["pontos"] if acertou else 0,
        })

    historico.sort(key=lambda h: (h["jogo"]["partida_data"], h["jogo"]["id"]), reverse=True)
    finalizados = [h for h in historico if h["finalizado"]]
    acertos = sum(1 for h in finalizados if h["acertou"])

    # Sequência de jogos acertados, em ordem cronológica.
    acerto_por_jogo = {}
    for h in reversed(finalizados):
        jogo_id = h["jogo"]["id"]
        acerto_por_jogo[jogo_id] = acerto_por_jogo.get(jogo_id, False) or h["acertou"]

    melhor_sequencia = sequencia = 0
    for acertou in acerto_por_jogo.values():
        sequencia = sequencia + 1 if acertou else 0
        melhor_sequencia = max(melhor_sequencia, sequencia)

    selecoes = {}
    for h in historico:
        for lado in ("casa", "visitante"):
            selecoes[h["jogo"][lado]["id"]] = h["jogo"][lado]

    return {
        "user_id": usuario["id"],
        "pontos": usuario["pontos"] or 0,
        "acertos": acertos,
        "palpites": len(finalizados),
        "taxa_acerto": acertos / len(finalizados) if finalizados else 0,
        "perfil": {chave: perfil.get(chave, 0) for chave in ("1", "E", "2")},
        "times_favoritos": [
            {"clube": selecoes[selecao_id], "vezes": vezes}
            for selecao_id, vezes in selecoes_apostadas.most_common(3)
        ],
        "maior_zebra": None,
        "melhor_sequencia": melhor_sequencia,
        "jogos_com_palpite_duplo": sum(1 for n in palpites_por_jogo.values() if n > 1),
        "historico": historico,
    }


# ----------------------------------------------------------------------------------
# Aposta da fase de grupos

def _lista_json(valor):
    try:
        lista = json.loads(valor or "[]")
    except (TypeError, ValueError):
        return []
    return [str(item) for item in lista] if isinstance(lista, list) else []


def get_ranking_aposta_grupos():
    """Ranking das apostas finalizadas, comparadas com a classificação final dos grupos.

    Acertos são as escolhas de cada categoria que aparecem na lista correspondente
    do JSON de classificação: líderes em primeiros_colocados, classificados em
    classificados e lanternas em ultimos_colocados. Retorna None se o JSON não
    existir.
    """
    if not CLASSIFICACAO_PATH.exists():
        return None

    with CLASSIFICACAO_PATH.open(encoding="utf-8") as arquivo:
        classificacao = json.load(arquivo)

    reais = {
        "lideres": {str(i) for i in classificacao.get("primeiros_colocados", [])},
        "classificados": {str(i) for i in classificacao.get("classificados", [])},
        "lanternas": {str(i) for i in classificacao.get("ultimos_colocados", [])},
    }

    conn, cursor = get_db_connection()
    selecoes = get_selecoes(cursor)
    cursor.execute("SELECT user_id, lideres, classificados, lanternas, finalizada FROM apostas_copa")
    apostas = cursor.fetchall()
    conn.close()

    linhas = []
    for row in apostas:
        if not row["finalizada"]:
            continue
        linha = {"user_id": row["user_id"], "categorias": {}}
        total = 0
        for categoria in LIMITES_APOSTA:
            escolhidas = _lista_json(row[categoria])
            acertos = sum(1 for s in escolhidas if s in reais[categoria])
            total += acertos
            linha["categorias"][categoria] = {
                "acertos": acertos,
                "completa": acertos == LIMITES_APOSTA[categoria],
                "escolhas": [
                    {**montar_selecao(selecoes, s), "acertou": s in reais[categoria]}
                    for s in escolhidas
                ],
            }
        linha["total"] = total
        linha["cravou"] = total == sum(LIMITES_APOSTA.values())
        linhas.append(linha)

    linhas.sort(key=lambda l: (-l["total"], l["user_id"]))
    for posicao, linha in enumerate(linhas, start=1):
        linha["posicao"] = posicao

    return {
        "ranking": linhas,
        "limites": LIMITES_APOSTA,
        "total_escolhas": sum(LIMITES_APOSTA.values()),
        "nao_finalizadas": sum(1 for row in apostas if not row["finalizada"]),
    }
