import os
import json
import sqlite3
from datetime import datetime
from datetime import datetime
import discord
from zoneinfo import ZoneInfo
from pathlib import Path

from .endpoints_get_jogos import get_lista_jogos

ESPORTES_CHANNEL_ID = os.getenv('ESPORTES_CHANNEL_ID')

# Um banco por temporada: em 2027, trocar para "quack_bet_br_2027.db" (o bot cria
# o banco novo vazio e o de 2026 fica intacto no disco).
QUACK_BET_DB = "quack_bet_br_2026.db"
# Nome usado até 10/12/2026; renomeado por migrar_nome_banco() no primeiro start.
QUACK_BET_DB_ANTIGO = "quack_bet.db"

# Pontos por acerto conforme a raridade, por temporada (ano de partida_data):
# (fração máxima de acertadores, pontos). O limite entra na faixa mais rara:
# 3 acertos em 12 palpites (25%) ficam na primeira faixa.
# Ano sem entrada usa a regra mais recente anterior a ele.
FAIXAS_POR_TEMPORADA = {
    2026: [(0.25, 200), (0.50, 150), (0.75, 100), (1.00, 50)],
    2027: [(0.25, 250), (0.50, 200), (0.75, 150), (1.00, 100)],
}
TIMES_BR_JSON_PATH = Path(__file__).parent.parent / 'data' / 'times_br.json'


def _load_clubes_br():
    try:
        with TIMES_BR_JSON_PATH.open(encoding='utf-8') as file:
            return json.load(file)
    except Exception:
        return []


clubes_serie_a = _load_clubes_br()


def get_clubes_br_por_id(clube_id):
    return next((clube for clube in clubes_serie_a if str(clube.get('id')) == str(clube_id)), None)

def get_db_connection():
    conn = sqlite3.connect(QUACK_BET_DB)
    return conn, conn.cursor()


def migrar_nome_banco():
    """Renomeia quack_bet.db → QUACK_BET_DB, se o novo ainda não existe. Nunca sobrescreve."""
    antigo, novo = Path(QUACK_BET_DB_ANTIGO), Path(QUACK_BET_DB)
    if antigo == novo or novo.exists() or not antigo.exists():
        return

    antigo.rename(novo)
    print(f"Quack Bet: banco renomeado: {antigo} → {novo}")


def setup_quack_bet_database():
    migrar_nome_banco()
    conn, cursor = get_db_connection()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id TEXT PRIMARY KEY,
            pontos REAL DEFAULT 0,
            acertos INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS jogos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partida_id INTEGER,
            partida_data TEXT,
            status INTEGER DEFAULT 0,
            clube_casa TEXT,
            clube_visitante TEXT,
            palpites_clube_casa INTEGER DEFAULT 0,
            palpites_empate INTEGER DEFAULT 0,
            palpites_clube_visitante INTEGER DEFAULT 0,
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
    """)
    conn.commit()
    conn.close()

emoji_para_palpite = {
    '1️⃣': '1',   # emoji número 1 salva string "1"
    '🇪': 'E',   # emoji da letra E salva string "E"
    '2️⃣': '2',   # emoji número 2 salva string "2"
}


async def ler_palpites_mensagem(bot, message_id):
    """Lê os palpites atuais das reações de um jogo postado, sem gravar nada.

    Retorna [(user_id, palpite)]. Lança exceção se a mensagem não puder ser lida.
    """
    channel_id = os.getenv('ESPORTES_CHANNEL_ID')
    channel = bot.get_channel(int(channel_id)) if channel_id else None
    if channel is None:
        raise RuntimeError("Canal de esportes não encontrado.")

    mensagem = await channel.fetch_message(int(message_id))

    palpites = []
    for reaction in mensagem.reactions:
        palpite_valor = emoji_para_palpite.get(str(reaction.emoji))
        if palpite_valor is None:
            continue

        async for user in reaction.users():
            if not user.bot:
                palpites.append((str(user.id), palpite_valor))

    return palpites


def corrigir_message_ids():
    correcoes = {
        346589: "1484961038754517062",
        346585: "1484961044915818498",
        346587: "1484961052608303287",
        346586: "1484961059239493714",
        346590: "1484961066172813384",
        346592: "1484961076658307318",
        346594: "1484961088515608636",
        346591: "1484961111894917222",
        346593: "1484961125345919077",
        346588: "1484961130928672963",
    }

    conn, cursor = get_db_connection()

    for partida_id, message_id in correcoes.items():
        cursor.execute("""
            UPDATE jogos
            SET message_id = ?
            WHERE partida_id = ?
        """, (message_id, partida_id))
        print(f"Atualizado partida_id {partida_id} -> message_id {message_id}")

    conn.commit()
    conn.close()
    print("Correção de message_id concluída!")


# ----------------------------------------------------------------------------------

async def catalogar_novos_jogos():
    conn, cursor = get_db_connection()
    jogos = get_lista_jogos()
    novos = 0

    for jogo in jogos:
        partida_id = jogo["partida_id"]

        cursor.execute(
            "SELECT 1 FROM jogos WHERE partida_id = ?",
            (partida_id,)
        )
        existe = cursor.fetchone()

        if existe:
            continue

        cursor.execute("""
            INSERT INTO jogos (
                partida_id,
                partida_data,
                clube_casa,
                clube_visitante
            ) VALUES (?, ?, ?, ?)
        """, (
            partida_id,
            jogo["partida_data"],
            jogo["clube_casa_id"],
            jogo["clube_visitante_id"],
        ))

        novos += 1

    print(f'NOVOS JOGOS CATALOGADOS - {novos}')
    
    conn.commit()
    conn.close()
    
    return novos


async def processar_palpites(bot):
    guild = bot.guilds[0]
    channel = guild.get_channel(1374763664305029212)
    
    conn, cursor = get_db_connection()
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    agora_str = agora.strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        SELECT id, partida_id, partida_data, clube_casa, clube_visitante, message_id
        FROM jogos
        WHERE status IN (0, 1)
        AND partida_data <= ?
    """, (agora_str,))

    jogos_db = cursor.fetchall()
    conn.close()

    print(f'PROCESSANDO PALPITES ({agora_str}):')
    print(f"Número de jogos: {len(jogos_db)}")
    
    resultado = []

    for jogo in jogos_db:
        jogo_id, partida_id, partida_data, clube_casa, clube_visitante, message_id = jogo

        time_casa = get_clubes_br_por_id(clube_casa)
        time_visitante = get_clubes_br_por_id(clube_visitante)

        print(f'JOGO {jogo_id}/{partida_id} . {partida_data} - {time_casa["nome"]} x {time_visitante["nome"]}')

        contagem = {'1': 0, 'E': 0, '2': 0}

        try:
            mensagem = await channel.fetch_message(int(message_id))
        except Exception as e:
            print(f"Erro ao buscar mensagem {message_id}: {e}")
            continue

        if not mensagem:
            print(f"Mensagem {message_id} não encontrada.")
            continue

        conn, cursor = get_db_connection()

        for reaction in mensagem.reactions:
            palpite_valor = emoji_para_palpite.get(str(reaction.emoji))
            if palpite_valor is None:
                continue

            async for user in reaction.users():
                if user.bot:
                    continue

                cursor.execute("""
                    SELECT id FROM usuarios WHERE id = ?
                """, (str(user.id),))
                usuario = cursor.fetchone()

                if not usuario:
                    cursor.execute("""
                        INSERT INTO usuarios (id)
                        VALUES (?)
                    """, (str(user.id),))

                contagem[palpite_valor] += 1

                cursor.execute("""
                    INSERT INTO palpites (user_id, jogo_id, palpite)
                    VALUES (?, ?, ?)
                """, (str(user.id), jogo_id, palpite_valor))

        cursor.execute("""
            UPDATE jogos
            SET palpites_clube_casa = ?,
                palpites_empate = ?,
                palpites_clube_visitante = ?,
                status = 2
            WHERE id = ?
        """, (contagem['1'], contagem['E'], contagem['2'], jogo_id))

        conn.commit()
        conn.close()

        resultado.append({
            "partida_id": partida_id,
            "clube_casa": clube_casa,
            "clube_visitante": clube_visitante,
            "palpites": contagem
        })

    return resultado

async def registrar_resultado(partida_id: int, resultado: str):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT id, status, clube_casa, clube_visitante,
               palpites_clube_casa, palpites_empate, palpites_clube_visitante
        FROM jogos
        WHERE partida_id = ?
    """, (partida_id,))
    jogo = cursor.fetchone()

    if not jogo:
        conn.close()
        raise ValueError(f"Jogo com id {partida_id} não encontrado.")

    id, status_atual, clube_casa, clube_visitante, pc, pe, pv = jogo

    if status_atual != 2:
        conn.close()
        raise ValueError(f"Jogo {partida_id} não pode ser atualizado. Status atual: {status_atual}")

    cursor.execute("""
        UPDATE jogos
        SET status = 3,
            resultado = ?
        WHERE partida_id = ?
    """, (resultado, partida_id))

    conn.commit()
    conn.close()

    pontuacao = await pontuar_usuarios(id, resultado)

    return {
        "partida_id": partida_id,
        "clube_casa": clube_casa,
        "clube_visitante": clube_visitante,
        "resultado": resultado,
        "acertadores": pontuacao["acertadores"],
        "pontos_distribuidos": pontuacao["pontos_distribuidos"]
    }


def temporada_do_jogo(partida_data):
    """'2026-05-10 16:00:00' → 2026. Data ausente ou inválida → temporada atual."""
    try:
        return int(str(partida_data)[:4])
    except (TypeError, ValueError):
        return datetime.now(ZoneInfo("America/Sao_Paulo")).year


def faixas_da_temporada(temporada):
    anteriores = [ano for ano in FAIXAS_POR_TEMPORADA if ano <= temporada]
    ano = max(anteriores) if anteriores else min(FAIXAS_POR_TEMPORADA)
    return FAIXAS_POR_TEMPORADA[ano]


def calcular_pontos_por_acerto(acertadores, total, temporada):
    """Pontos de cada acertador de um jogo, pela fração de palpites que acertaram,
    com as faixas da temporada do jogo.

    Ninguém acertou (ou jogo sem palpites) → 0.
    """
    if not acertadores or not total:
        return 0

    faixas = faixas_da_temporada(temporada)
    fracao = acertadores / total
    for limite, pontos in faixas:
        if fracao <= limite:
            return pontos

    return faixas[-1][1]


async def pontuar_usuarios(id: int, resultado: str):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT palpites_clube_casa, palpites_empate, palpites_clube_visitante, partida_data
        FROM jogos
        WHERE id = ?
    """, (id,))
    jogo = cursor.fetchone()

    if not jogo:
        conn.close()
        raise ValueError(f"Jogo {id} não encontrado.")

    pc, pe, pv, partida_data = jogo
    contagem = {"1": pc, "E": pe, "2": pv}

    if resultado not in contagem:
        conn.close()
        raise ValueError(f"Resultado inválido: {resultado}")

    if contagem[resultado] == 0:
        conn.close()
        return {"pontos_distribuidos": 0, "acertadores": 0}

    pontos = calcular_pontos_por_acerto(contagem[resultado], pc + pe + pv, temporada_do_jogo(partida_data))

    cursor.execute("""
        SELECT user_id
        FROM palpites
        WHERE jogo_id = ?
          AND palpite = ?
    """, (id, resultado))

    palpites_corretos = cursor.fetchall()

    print(palpites_corretos)

    for (user_id,) in palpites_corretos:
        print(user_id)
        cursor.execute("""
            UPDATE usuarios
            SET pontos = pontos + ?,
                acertos = acertos + 1
            WHERE id = ?
        """, (pontos, user_id))

    conn.commit()
    conn.close()

    return {
        "pontos_distribuidos": pontos,
        "acertadores": len(palpites_corretos)
    }


def recalcular_pontos(aplicar=False):
    """Refaz usuarios.pontos de todos a partir de palpites e dos jogos finalizados,
    com as faixas da temporada de cada jogo. Não mexe em acertos, jogos ou palpites.

    Sem `aplicar`, só calcula. Com `aplicar`, faz backup do banco
    (QUACK_BET_DB.bak-AAAAMMDD-HHMMSS) e grava tudo numa única transação.

    Função síncrona de propósito: chamada direto de um comando, roda inteira sem
    ceder o loop do bot, então nenhum /registrar_resultado entra no meio.

    Retorna {"jogos", "usuarios": [{user_id, pontos_antigos, pontos_novos, acertos}]
    em ordem nova, "fora": [user_ids com acerto fora de usuarios], "backup"}.
    """
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT id, resultado, palpites_clube_casa, palpites_empate, palpites_clube_visitante, partida_data
        FROM jogos
        WHERE status = 3
    """)
    pontos_jogo = {}
    for jogo_id, resultado, casa, empate, visitante, partida_data in cursor.fetchall():
        contagem = {"1": casa, "E": empate, "2": visitante}
        pontos_jogo[jogo_id] = (
            resultado,
            calcular_pontos_por_acerto(contagem.get(resultado, 0), casa + empate + visitante, temporada_do_jogo(partida_data)),
        )

    cursor.execute("SELECT user_id, jogo_id, palpite FROM palpites")
    novos = {}
    for user_id, jogo_id, palpite in cursor.fetchall():
        jogo = pontos_jogo.get(jogo_id)
        if jogo and palpite == jogo[0]:
            novos[user_id] = novos.get(user_id, 0) + jogo[1]

    cursor.execute("SELECT id, pontos, acertos FROM usuarios")
    usuarios = [
        {"user_id": user_id, "pontos_antigos": pontos or 0, "pontos_novos": novos.get(user_id, 0), "acertos": acertos or 0}
        for user_id, pontos, acertos in cursor.fetchall()
    ]

    antigos = sorted(usuarios, key=lambda u: (-u["pontos_antigos"], -u["acertos"]))
    for posicao, usuario in enumerate(antigos, start=1):
        usuario["posicao_antiga"] = posicao
    usuarios.sort(key=lambda u: (-u["pontos_novos"], -u["acertos"]))

    backup = None
    if aplicar:
        backup = f"{QUACK_BET_DB}.bak-{datetime.now(ZoneInfo('America/Sao_Paulo')):%Y%m%d-%H%M%S}"
        copia = sqlite3.connect(backup)
        conn.backup(copia)
        copia.close()

        with conn:  # uma transação: grava tudo ou nada
            conn.executemany(
                "UPDATE usuarios SET pontos = ? WHERE id = ?",
                [(u["pontos_novos"], u["user_id"]) for u in usuarios],
            )

    conn.close()

    return {
        "jogos": len(pontos_jogo),
        "usuarios": usuarios,
        "fora": sorted(set(novos) - {u["user_id"] for u in usuarios}),
        "backup": backup,
    }


def get_proximos_jogos(limite=15):
    conn, cursor = get_db_connection()
    agora = datetime.now().isoformat(sep=" ", timespec="seconds")

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante
        FROM jogos
        WHERE partida_data >= ?
        ORDER BY partida_data ASC
        LIMIT ?
    """, (agora, limite))

    rows = cursor.fetchall()
    conn.close()

    jogos = [
        {
            "partida_id": row[0],
            "partida_data": row[1],
            "clube_casa_id": row[2],
            "clube_visitante_id": row[3],
        }
        for row in rows
    ]

    return jogos


async def get_jogos_postagem():
    await catalogar_novos_jogos()

    conn, cursor = get_db_connection()
    agora = datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(sep=" ", timespec="seconds")

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante
        FROM jogos
        WHERE status = 0
          AND message_id IS NULL
          AND partida_data >= ?
        ORDER BY partida_data ASC
    """, (agora,))

    rows = cursor.fetchall()
    conn.close()

    jogos = [
        {
            "partida_id": row[0],
            "partida_data": row[1],
            "clube_casa_id": row[2],
            "clube_visitante_id": row[3],
        }
        for row in rows
    ]

    return jogos


def atualizar_message_id(partida_id, message_id):
    conn, cursor = get_db_connection()

    cursor.execute("""
        UPDATE jogos
        SET message_id = ?,
            status = 1
        WHERE partida_id = ?
    """, (str(message_id), partida_id))
    
    conn.commit()
    conn.close()


def get_ranking(tipo="pontos"):
    conn, cursor = get_db_connection()

    if tipo == "pontos":
        cursor.execute("""
            SELECT id, pontos
            FROM usuarios
            ORDER BY pontos DESC
        """)
    elif tipo == "acertos":
        cursor.execute("""
            SELECT id, acertos
            FROM usuarios
            ORDER BY acertos DESC
        """)

    usuarios = cursor.fetchall()
    conn.close()
    return usuarios



def get_jogos_por_status(status: int):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante, status, message_id
        FROM jogos
        WHERE status = ?
        ORDER BY partida_data ASC
    """, (status,))

    rows = cursor.fetchall()
    conn.close()

    jogos = [
        {
            "partida_id": row[0],
            "partida_data": row[1],
            "clube_casa": row[2],
            "clube_visitante": row[3],
            "status": row[4],
            "message_id": row[5]
        }
        for row in rows
    ]

    return jogos


def get_usuarios():
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT id, pontos, acertos
        FROM usuarios
        ORDER BY pontos DESC, acertos DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    usuarios = [
        {
            "id": row[0],
            "pontos": row[1],
            "acertos": row[2],
        }
        for row in rows
    ]

    return usuarios


def atualizar_usuario(user_id: str, pontos: float, acertos: int):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT id
        FROM usuarios
        WHERE id = ?
    """, (str(user_id),))
    usuario = cursor.fetchone()

    if not usuario:
        conn.close()
        raise ValueError(f"Usuário com id {user_id} não encontrado.")

    cursor.execute("""
        UPDATE usuarios
        SET pontos = ?,
            acertos = ?
        WHERE id = ?
    """, (pontos, acertos, str(user_id)))

    conn.commit()
    conn.close()

    return {
        "id": str(user_id),
        "pontos": pontos,
        "acertos": acertos,
    }

async def listar_palpites_jogo(jogo_id: int):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT p.user_id, p.palpite
        FROM palpites p
        WHERE p.jogo_id = ?
    """, (jogo_id,))

    palpites = cursor.fetchall()
    conn.close()

    return palpites