"""TEMPORÁRIO: grava a rodada nos jogos que já estavam no banco antes da coluna.

Usado só por /sincronizar_rodadas. Para remover, apagar este arquivo e
commands/sincronizar_rodadas.py; nenhum outro os importa.
"""
from src.utils.bancos import TEMPORADA_QUACK_BET
from src.utils.rodadas_br import carregar_rodadas

from .quack_banco import get_db_connection


def _carregar_rodadas_obrigatorias():
    """Levanta ValueError se não der para ler as rodadas da temporada ativa."""
    try:
        rodadas = carregar_rodadas(TEMPORADA_QUACK_BET)
    except (OSError, ValueError) as e:
        raise ValueError(f"O arquivo de rodadas de {TEMPORADA_QUACK_BET} está ausente ou inválido: {e}") from e

    if not rodadas:
        raise ValueError(f"Não há rodadas cadastradas para {TEMPORADA_QUACK_BET}.")

    return rodadas


def _gravar_rodadas(cursor, rodadas):
    """Grava só onde a rodada é diferente. Devolve (atualizados, já certos, sem rodada)."""
    cursor.execute("""
        SELECT id, partida_id, partida_data, status, clube_casa, clube_visitante, message_id, rodada
        FROM jogos
        ORDER BY partida_data ASC
    """)
    colunas = [coluna[0] for coluna in cursor.description]
    jogos = [dict(zip(colunas, linha)) for linha in cursor.fetchall()]

    atualizados, ja_certos, sem_rodada = [], 0, []
    for jogo in jogos:
        rodada = rodadas.get((str(jogo["clube_casa"]), str(jogo["clube_visitante"])))
        if rodada is None:
            sem_rodada.append(jogo)
        elif jogo["rodada"] == rodada:
            ja_certos += 1
        else:
            cursor.execute("UPDATE jogos SET rodada = ? WHERE id = ?", (rodada, jogo["id"]))
            atualizados.append({**jogo, "rodada": rodada, "rodada_anterior": jogo["rodada"]})

    return atualizados, ja_certos, sem_rodada


def sincronizar_rodadas():
    """Grava a rodada de todos os jogos, em qualquer status, numa única transação.

    Altera só a coluna rodada. Devolve (lista dos atualizados, quantidade dos já certos,
    lista dos sem rodada no arquivo, que não são alterados). Levanta exceção sem gravar nada.
    Chamada bloqueante: use em asyncio.to_thread.
    """
    rodadas = _carregar_rodadas_obrigatorias()

    conn, cursor = get_db_connection()
    try:
        cursor.execute("BEGIN IMMEDIATE")
        atualizados, ja_certos, sem_rodada = _gravar_rodadas(cursor, rodadas)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    for jogo in atualizados:
        if jogo["rodada_anterior"] is not None:
            print(f"[rodadas] jogo id={jogo['id']} rodada {jogo['rodada_anterior']} -> {jogo['rodada']}")
    print(
        f"[rodadas] {len(atualizados)} atualizados, {ja_certos} já certos, "
        f"{len(sem_rodada)} sem rodada."
    )

    return atualizados, ja_certos, sem_rodada
