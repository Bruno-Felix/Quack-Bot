import sqlite3

from src.utils import bancos

def get_db_copa_connection():
    conn = sqlite3.connect(bancos.CAMINHO_COPA)
    return conn, conn.cursor()

def setup_quack_bet_copa_database():
    conn, cursor = get_db_copa_connection()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id TEXT PRIMARY KEY,
            pontos INTEGER DEFAULT 0
        );
                         
        CREATE TABLE IF NOT EXISTS selecoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT,
            grupo_id TEXT,
            tier INTEGER,
            bandeira TEXT        
        );

        CREATE TABLE IF NOT EXISTS jogos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status INTEGER DEFAULT 0,
            partida_id INTEGER,
            partida_data TEXT,
            partida_hora TEXT,
            selecao_mandante_id TEXT,
            selecao_visitante_id TEXT,
            grupo_id TEXT,
            rodada_id TEXT,
            palpites_selecao_mandante INTEGER DEFAULT 0,
            palpites_empate INTEGER DEFAULT 0,
            palpites_selecao_visitante INTEGER DEFAULT 0,
            resultado TEXT,
            message_id TEXT
        );
                         
        CREATE TABLE IF NOT EXISTS palpites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            jogo_id INTEGER,
            palpite TEXT,
            FOREIGN KEY (jogo_id) REFERENCES jogos(id)
        );

        CREATE TABLE IF NOT EXISTS apostas_copa (
            user_id TEXT PRIMARY KEY,
            lideres TEXT,
            classificados TEXT,
            lanternas TEXT,
            created_at TEXT,
            updated_at TEXT,
            finalizada INTEGER DEFAULT 0
        );
    """)

    cursor.execute("PRAGMA table_info(apostas_copa)")
    colunas_apostas = {coluna[1] for coluna in cursor.fetchall()}
    if "finalizada" not in colunas_apostas:
        cursor.execute("ALTER TABLE apostas_copa ADD COLUMN finalizada INTEGER DEFAULT 0")

    conn.commit()
    conn.close()


def get_ranking_copa():
    conn, cursor = get_db_copa_connection()

    cursor.execute("""
        SELECT
            id,
            pontos
        FROM usuarios
        ORDER BY pontos DESC, id
    """)

    ranking = cursor.fetchall()

    conn.close()

    return ranking
