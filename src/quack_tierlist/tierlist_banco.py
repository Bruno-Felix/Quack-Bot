import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from src.quack_tierlist.marcas import PRIMEIRA_TEMPORADA_VOTOS
from src.quack_tierlist.projecao import TAMANHOS_TIERS, calcular_consenso
from src.utils import bancos
from src.utils.clubes_br import clubes_da_temporada

VOTACAO_ABERTA = "aberta"
VOTACAO_FECHADA = "fechada"

RODADAS_TEMPORADA = 38
JOGOS_POR_RODADA = 10


def _temporada_ativa():
    return bancos.TEMPORADA_TIERLIST


def _exigir_ativa(temporada):
    if int(temporada) != _temporada_ativa():
        raise ValueError(
            f"A tierlist de {temporada} é somente leitura; só a de {_temporada_ativa()} aceita alterações."
        )


def get_db_connection(temporada=None):
    """Conexão do banco da temporada: leitura e escrita só na ativa.

    Outras temporadas abrem em modo somente leitura (nunca cria nem altera o arquivo)
    e levantam sqlite3.OperationalError se o arquivo não existir.
    """
    if temporada is None or int(temporada) == _temporada_ativa():
        conn = sqlite3.connect(bancos.caminho_tierlist(_temporada_ativa()))
    else:
        conn = bancos.conectar_somente_leitura(bancos.caminho_tierlist(temporada))
    return conn, conn.cursor()


def _banco_existe(temporada):
    temporada = _temporada_ativa() if temporada is None else temporada
    return bancos.caminho_tierlist(temporada).exists()


def _registrar_erro(contexto, erro):
    print(f"[tierlist_banco] erro em {contexto}: {erro}")


def agora():
    return datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d %H:%M:%S")


def setup_tierlist_database():
    conn, cursor = get_db_connection()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS partidas (
            partida_id INTEGER PRIMARY KEY,
            temporada INTEGER,
            rodada INTEGER,
            partida_data TEXT,
            clube_casa_id INTEGER,
            clube_visitante_id INTEGER,
            placar_casa INTEGER,
            placar_visitante INTEGER,
            atualizado_em TEXT
        );

        CREATE TABLE IF NOT EXISTS votacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            temporada INTEGER,
            rodada_referencia INTEGER,
            aberta_em TEXT,
            fechada_em TEXT,
            status TEXT DEFAULT 'aberta'
        );

        CREATE TABLE IF NOT EXISTS votos (
            votacao_id INTEGER,
            user_id TEXT,
            clube_id INTEGER,
            tier INTEGER,
            votado_em TEXT,
            PRIMARY KEY (votacao_id, user_id, clube_id),
            FOREIGN KEY (votacao_id) REFERENCES votacoes(id)
        );

        CREATE TABLE IF NOT EXISTS tierlists (
            votacao_id INTEGER,
            clube_id INTEGER,
            tier INTEGER,
            media REAL,
            posicao INTEGER,
            PRIMARY KEY (votacao_id, clube_id),
            FOREIGN KEY (votacao_id) REFERENCES votacoes(id)
        );
    """)
    conn.commit()
    conn.close()


# ----------------------------------------------------------------------------------
# Partidas

def salvar_partidas(temporada, partidas):
    """Insere ou atualiza as partidas da temporada ativa (data e placar podem mudar).

    Levanta ValueError para outra temporada: o banco dela é somente leitura.
    """
    _exigir_ativa(temporada)
    conn, cursor = get_db_connection()

    atualizado_em = agora()

    cursor.executemany("""
        INSERT INTO partidas (
            partida_id, temporada, rodada, partida_data, clube_casa_id,
            clube_visitante_id, placar_casa, placar_visitante, atualizado_em
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(partida_id) DO UPDATE SET
            temporada = excluded.temporada,
            rodada = excluded.rodada,
            partida_data = excluded.partida_data,
            clube_casa_id = excluded.clube_casa_id,
            clube_visitante_id = excluded.clube_visitante_id,
            placar_casa = excluded.placar_casa,
            placar_visitante = excluded.placar_visitante,
            atualizado_em = excluded.atualizado_em
    """, [
        (
            p["partida_id"], temporada, p["rodada"], p["partida_data"], p["clube_casa_id"],
            p["clube_visitante_id"], p["placar_casa"], p["placar_visitante"], atualizado_em,
        )
        for p in partidas
    ])

    conn.commit()
    conn.close()
    return len(partidas)


def contar_partidas(temporada):
    conn, cursor = get_db_connection(temporada)
    cursor.execute("SELECT COUNT(*) FROM partidas WHERE temporada = ?", (temporada,))
    total = cursor.fetchone()[0]
    conn.close()
    return total


def get_clubes_temporada(temporada):
    """Clubes da temporada, ordenados por nome: [(clube_id, nome, emoji)].

    Vêm do JSON de clubes da temporada (clubes_br), não dos jogos: a votação
    não depende da sincronização com a ESPN.
    """
    clubes = [(int(c["id"]), c["nome"], c.get("emoji")) for c in clubes_da_temporada(temporada)]
    return sorted(clubes, key=lambda c: c[1])


def get_rodada_atual(temporada):
    """Rodada seguinte à última com jogo disputado (1 se nenhum jogo terminou).

    Sem rodada nos jogos (ESPN), estima por JOGOS_POR_RODADA jogos disputados por rodada.
    """
    conn, cursor = get_db_connection(temporada)
    cursor.execute(
        "SELECT MAX(rodada), COUNT(*) FROM partidas WHERE temporada = ? AND placar_casa IS NOT NULL",
        (temporada,),
    )
    ultima, disputados = cursor.fetchone()
    conn.close()

    if ultima:
        return min(ultima + 1, RODADAS_TEMPORADA)
    return min(disputados // JOGOS_POR_RODADA + 1, RODADAS_TEMPORADA)


# ----------------------------------------------------------------------------------
# Votações

def get_votacao_aberta():
    conn, cursor = get_db_connection()
    cursor.execute(
        "SELECT id, temporada, rodada_referencia, aberta_em FROM votacoes WHERE status = ? ORDER BY id DESC LIMIT 1",
        (VOTACAO_ABERTA,),
    )
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {"id": row[0], "temporada": row[1], "rodada_referencia": row[2], "aberta_em": row[3]}


def abrir_votacao(temporada, rodada_referencia):
    _exigir_ativa(temporada)
    if get_votacao_aberta():
        raise ValueError("Já existe uma votação aberta. Feche-a antes de abrir outra.")

    conn, cursor = get_db_connection()
    cursor.execute(
        "INSERT INTO votacoes (temporada, rodada_referencia, aberta_em, status) VALUES (?, ?, ?, ?)",
        (temporada, rodada_referencia, agora(), VOTACAO_ABERTA),
    )
    votacao_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return votacao_id


def salvar_voto(votacao_id, user_id, tiers):
    """Grava o voto do usuário (substitui o anterior). tiers: {clube_id: tier}."""
    conn, cursor = get_db_connection()

    cursor.execute("SELECT status FROM votacoes WHERE id = ?", (votacao_id,))
    row = cursor.fetchone()
    if not row or row[0] != VOTACAO_ABERTA:
        conn.close()
        raise ValueError("Essa votação já foi encerrada.")

    votado_em = agora()
    cursor.execute("DELETE FROM votos WHERE votacao_id = ? AND user_id = ?", (votacao_id, str(user_id)))
    cursor.executemany(
        "INSERT INTO votos (votacao_id, user_id, clube_id, tier, votado_em) VALUES (?, ?, ?, ?, ?)",
        [(votacao_id, str(user_id), clube_id, tier, votado_em) for clube_id, tier in tiers.items()],
    )
    conn.commit()
    conn.close()


def usuario_ja_votou(votacao_id, user_id):
    conn, cursor = get_db_connection()
    cursor.execute(
        "SELECT 1 FROM votos WHERE votacao_id = ? AND user_id = ? LIMIT 1",
        (votacao_id, str(user_id)),
    )
    votou = cursor.fetchone() is not None
    conn.close()
    return votou


def _contar_votantes(cursor, votacao_id):
    cursor.execute("SELECT COUNT(DISTINCT user_id) FROM votos WHERE votacao_id = ?", (votacao_id,))
    return cursor.fetchone()[0]


def contar_votantes(votacao_id, temporada=None):
    """Votantes da votação; None só se o arquivo do banco da temporada não existe.

    Qualquer outro erro do SQLite (inclusive tabela ausente) é impresso e propagado.
    """
    if not _banco_existe(temporada):
        return None

    conn, cursor = get_db_connection(temporada)
    try:
        return _contar_votantes(cursor, votacao_id)
    except sqlite3.OperationalError as erro:
        _registrar_erro("contar_votantes", erro)
        raise
    finally:
        conn.close()


def fechar_votacao():
    """Fecha a votação aberta, calcula o consenso e congela a tierlist.

    A tierlist passa a valer para os jogos a partir do fechamento.
    """
    votacao = get_votacao_aberta()
    if not votacao:
        raise ValueError("Não há votação aberta.")

    conn, cursor = get_db_connection()
    cursor.execute("SELECT user_id, clube_id, tier FROM votos WHERE votacao_id = ?", (votacao["id"],))
    votos = {}
    for user_id, clube_id, tier in cursor.fetchall():
        votos.setdefault(user_id, {})[clube_id] = tier

    if not votos:
        conn.close()
        raise ValueError("Ninguém votou ainda. A votação continua aberta.")

    clubes = get_clubes_temporada(votacao["temporada"])
    nomes = {clube_id: nome for clube_id, nome, _ in clubes}
    consenso = calcular_consenso(votos, [c[0] for c in clubes], nomes)

    cursor.executemany(
        "INSERT OR REPLACE INTO tierlists (votacao_id, clube_id, tier, media, posicao) VALUES (?, ?, ?, ?, ?)",
        [(votacao["id"], c["clube_id"], c["tier"], c["media"], c["posicao"]) for c in consenso],
    )
    cursor.execute(
        "UPDATE votacoes SET status = ?, fechada_em = ? WHERE id = ?",
        (VOTACAO_FECHADA, agora(), votacao["id"]),
    )
    conn.commit()
    conn.close()

    return {**votacao, "votantes": len(votos), "consenso": consenso}


def get_tierlist_atual(temporada):
    """Última tierlist fechada da temporada, ou None.

    Devolve None se não há tierlist fechada ou se o arquivo da temporada não existe
    (nunca é criado). Banco sem tabelas não é tratado como ausente: o erro do SQLite
    é impresso e propagado, porque indica arquivo corrompido ou fora do padrão.
    """
    if not _banco_existe(temporada):
        return None

    conn, cursor = get_db_connection(temporada)
    try:
        cursor.execute("""
            SELECT id, rodada_referencia, fechada_em FROM votacoes
            WHERE temporada = ? AND status = ?
            ORDER BY fechada_em DESC LIMIT 1
        """, (temporada, VOTACAO_FECHADA))
        votacao = cursor.fetchone()
        if not votacao:
            return None

        cursor.execute(
            "SELECT clube_id, tier, media, posicao FROM tierlists WHERE votacao_id = ? ORDER BY posicao",
            (votacao[0],),
        )
        clubes = [{"clube_id": r[0], "tier": r[1], "media": r[2], "posicao": r[3]} for r in cursor.fetchall()]
        votantes = _contar_votantes(cursor, votacao[0])
    except sqlite3.OperationalError as erro:
        _registrar_erro("get_tierlist_atual", erro)
        raise
    finally:
        conn.close()

    return {
        "votacao_id": votacao[0],
        "rodada_referencia": votacao[1],
        "fechada_em": votacao[2],
        "votantes": votantes,
        "clubes": clubes,
    }


def _ler_votos_fechados(temporada, contexto, leitura):
    """Executa leitura(cursor) no banco da temporada, sempre em modo somente leitura.

    Vale também para a temporada ativa: nunca cria nem altera o arquivo. Devolve None,
    sem abrir o banco, para temporada anterior aos votos por pessoa ou sem arquivo.
    Erro do SQLite é impresso e propagado.
    """
    if int(temporada) < PRIMEIRA_TEMPORADA_VOTOS or not _banco_existe(temporada):
        return None

    try:
        conn = bancos.conectar_somente_leitura(bancos.caminho_tierlist(temporada))
        try:
            return leitura(conn.cursor())
        finally:
            conn.close()
    except sqlite3.Error as erro:
        _registrar_erro(contexto, erro)
        raise


def get_votacoes_fechadas(temporada):
    """Votações fechadas da temporada, a mais recente primeiro (lista vazia se não há).

    [{"votacao_id", "rodada_referencia", "fechada_em"}]
    """
    def leitura(cursor):
        cursor.execute("""
            SELECT id, rodada_referencia, fechada_em FROM votacoes
            WHERE temporada = ? AND status = ?
            ORDER BY fechada_em DESC, id DESC
        """, (temporada, VOTACAO_FECHADA))
        return [
            {"votacao_id": r[0], "rodada_referencia": r[1], "fechada_em": r[2]}
            for r in cursor.fetchall()
        ]

    return _ler_votos_fechados(temporada, "get_votacoes_fechadas", leitura) or []


def get_dados_votacao(temporada, votacao_id):
    """Tudo o que marcas.calcular_marcas precisa de uma votação fechada.

    None se a votação não existe, está aberta ou é de outra temporada.
    {"votacao_id", "rodada_referencia", "fechada_em",
     "votos": {user_id (str): {clube_id: tier}}, "tiers_servidor": {clube_id: tier},
     "partidas": [dicts de todos os jogos da temporada]}
    """
    def leitura(cursor):
        cursor.execute(
            "SELECT id, rodada_referencia, fechada_em FROM votacoes WHERE id = ? AND temporada = ? AND status = ?",
            (votacao_id, temporada, VOTACAO_FECHADA),
        )
        votacao = cursor.fetchone()
        if not votacao:
            return None

        cursor.execute("SELECT user_id, clube_id, tier FROM votos WHERE votacao_id = ?", (votacao_id,))
        votos = {}
        for user_id, clube_id, tier in cursor.fetchall():
            votos.setdefault(user_id, {})[clube_id] = tier

        cursor.execute("SELECT clube_id, tier FROM tierlists WHERE votacao_id = ?", (votacao_id,))
        tiers_servidor = dict(cursor.fetchall())

        return {
            "votacao_id": votacao[0],
            "rodada_referencia": votacao[1],
            "fechada_em": votacao[2],
            "votos": votos,
            "tiers_servidor": tiers_servidor,
            "partidas": _ler_partidas(cursor, temporada),
        }

    return _ler_votos_fechados(temporada, "get_dados_votacao", leitura)


def _ler_partidas(cursor, temporada):
    colunas = (
        "partida_id", "rodada", "partida_data", "clube_casa_id",
        "clube_visitante_id", "placar_casa", "placar_visitante",
    )
    cursor.execute(f"SELECT {', '.join(colunas)} FROM partidas WHERE temporada = ?", (temporada,))
    return [dict(zip(colunas, r)) for r in cursor.fetchall()]


def get_dados_ranking(temporada):
    """Tudo o que o Ranking da Tierlist lê do banco da tierlist.

    None antes de 2027 ou sem o arquivo da temporada.
    {"votacoes": [{"votacao_id", "rodada_referencia", "fechada_em",
                   "votos": {user_id (str): {clube_id: tier}}}],  # só fechadas, a mais antiga primeiro
     "partidas": [dicts de todos os jogos da temporada]}
    """
    def leitura(cursor):
        cursor.execute("""
            SELECT id, rodada_referencia, fechada_em FROM votacoes
            WHERE temporada = ? AND status = ?
            ORDER BY fechada_em, id
        """, (temporada, VOTACAO_FECHADA))
        votacoes = [
            {"votacao_id": r[0], "rodada_referencia": r[1], "fechada_em": r[2], "votos": {}}
            for r in cursor.fetchall()
        ]
        votos_por_votacao = {v["votacao_id"]: v["votos"] for v in votacoes}

        cursor.execute("""
            SELECT votos.votacao_id, votos.user_id, votos.clube_id, votos.tier
            FROM votos
            JOIN votacoes ON votacoes.id = votos.votacao_id
            WHERE votacoes.temporada = ? AND votacoes.status = ?
        """, (temporada, VOTACAO_FECHADA))
        for votacao_id, user_id, clube_id, tier in cursor.fetchall():
            # Votação fechada entre as duas consultas não está na lista.
            if votacao_id in votos_por_votacao:
                votos_por_votacao[votacao_id].setdefault(user_id, {})[clube_id] = tier

        return {"votacoes": votacoes, "partidas": _ler_partidas(cursor, temporada)}

    return _ler_votos_fechados(temporada, "get_dados_ranking", leitura)


def validar_tiers(tiers, clube_ids):
    """Confere se o voto tem todos os clubes e os tamanhos de tier corretos."""
    if set(tiers) != set(clube_ids):
        return False
    for tier, tamanho in enumerate(TAMANHOS_TIERS, start=1):
        if sum(1 for t in tiers.values() if t == tier) != tamanho:
            return False
    return True
