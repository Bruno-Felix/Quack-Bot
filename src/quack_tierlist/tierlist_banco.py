import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from src.quack_bet.quack_banco import get_clubes_br_por_id
from src.quack_tierlist.projecao import TAMANHOS_TIERS, calcular_consenso
from src.utils import bancos

DB_PATH = bancos.caminho_tierlist(2026)

VOTACAO_ABERTA = "aberta"
VOTACAO_FECHADA = "fechada"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    return conn, conn.cursor()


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
    """Insere ou atualiza as partidas da temporada (data e placar podem mudar)."""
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


def get_temporada_atual():
    conn, cursor = get_db_connection()
    cursor.execute("SELECT MAX(temporada) FROM partidas")
    temporada = cursor.fetchone()[0]
    conn.close()
    return temporada


def get_clubes_temporada(temporada):
    """Clubes da temporada, ordenados por nome: [(clube_id, nome, emoji)]."""
    conn, cursor = get_db_connection()
    cursor.execute("""
        SELECT clube_casa_id FROM partidas WHERE temporada = ?
        UNION
        SELECT clube_visitante_id FROM partidas WHERE temporada = ?
    """, (temporada, temporada))
    ids = [row[0] for row in cursor.fetchall()]
    conn.close()

    clubes = []
    for clube_id in ids:
        clube = get_clubes_br_por_id(clube_id) or {}
        clubes.append((clube_id, clube.get("nome", f"Clube {clube_id}"), clube.get("emoji")))

    return sorted(clubes, key=lambda c: c[1])


def get_rodada_atual(temporada):
    """Rodada seguinte à última com jogo disputado (1 se nenhum jogo terminou)."""
    conn, cursor = get_db_connection()
    cursor.execute(
        "SELECT MAX(rodada) FROM partidas WHERE temporada = ? AND placar_casa IS NOT NULL",
        (temporada,),
    )
    ultima = cursor.fetchone()[0]
    conn.close()
    return min((ultima or 0) + 1, 38)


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


def contar_votantes(votacao_id):
    conn, cursor = get_db_connection()
    cursor.execute("SELECT COUNT(DISTINCT user_id) FROM votos WHERE votacao_id = ?", (votacao_id,))
    total = cursor.fetchone()[0]
    conn.close()
    return total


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
    """Última tierlist fechada da temporada, ou None."""
    conn, cursor = get_db_connection()
    cursor.execute("""
        SELECT id, rodada_referencia, fechada_em FROM votacoes
        WHERE temporada = ? AND status = ?
        ORDER BY fechada_em DESC LIMIT 1
    """, (temporada, VOTACAO_FECHADA))
    votacao = cursor.fetchone()

    if not votacao:
        conn.close()
        return None

    cursor.execute(
        "SELECT clube_id, tier, media, posicao FROM tierlists WHERE votacao_id = ? ORDER BY posicao",
        (votacao[0],),
    )
    clubes = [{"clube_id": r[0], "tier": r[1], "media": r[2], "posicao": r[3]} for r in cursor.fetchall()]
    conn.close()

    return {
        "votacao_id": votacao[0],
        "rodada_referencia": votacao[1],
        "fechada_em": votacao[2],
        "votantes": contar_votantes(votacao[0]),
        "clubes": clubes,
    }


def validar_tiers(tiers, clube_ids):
    """Confere se o voto tem todos os clubes e os tamanhos de tier corretos."""
    if set(tiers) != set(clube_ids):
        return False
    for tier, tamanho in enumerate(TAMANHOS_TIERS, start=1):
        if sum(1 for t in tiers.values() if t == tier) != tamanho:
            return False
    return True
