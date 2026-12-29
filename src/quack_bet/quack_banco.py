import contextlib
import json
import os
import sqlite3
from datetime import datetime, timedelta
import discord
from zoneinfo import ZoneInfo

from src.utils.bancos import (
    CAMINHO_PALPITES_APAGADOS,
    CAMINHO_QUACK_BET,
    TEMPORADA_QUACK_BET,
    caminho_brasileirao,
    conectar_somente_leitura,
)
from src.utils.clubes_br import arquivo_times, clubes_sem_cadastro, nome_clube
from src.utils.rodadas_br import rodada_do_jogo

from .endpoints_get_jogos import get_lista_jogos

QUACK_BOT_CHANNEL_ID = os.getenv('QUACK_BOT_CHANNEL_ID')

# Um banco por temporada: a ativa é definida em src/utils/bancos.py
# (TEMPORADA_QUACK_BET); os bancos dos anos anteriores ficam intactos.

# Pontos por acerto conforme a raridade, por temporada (ano de partida_data):
# (fração máxima de acertadores, pontos). O limite entra na faixa mais rara:
# 3 acertos em 12 palpites (25%) ficam na primeira faixa.
# Ano sem entrada usa a regra mais recente anterior a ele.
FAIXAS_POR_TEMPORADA = {
    2026: [(0.25, 200), (0.50, 150), (0.75, 100), (1.00, 50)],
    2027: [(0.25, 250), (0.50, 200), (0.75, 150), (1.00, 100)],
}

# Status 4: jogo sem resultado, encerrado de vez (ex.: adiado e nunca remarcado).
# Fica de fora do fechamento de palpites, da postagem e do registro de resultado.
STATUS_ARQUIVADO = 4
STATUS_CADASTRADO = 0
STATUS_POSTADO = 1
STATUS_ENCERRADO = 2
STATUS_FINALIZADO = 3
STATUS_COM_PALPITES = (STATUS_POSTADO, STATUS_ENCERRADO)

DIAS_ANTECEDENCIA_POSTAGEM = 5
FORMATO_DATA = "%Y-%m-%d %H:%M:%S"

# Jogo com palpites: mudança de até este número de dias de calendário só atualiza a data;
# acima disso (ou sem nova data), o jogo e os palpites são apagados.
DIAS_DE_TOLERANCIA_ADIAMENTO = 5
# A exclusão exige duas detecções do adiamento separadas por este intervalo.
INTERVALO_ENTRE_DETECCOES = timedelta(minutes=20)
ANTECEDENCIA_MINIMA_PARA_APAGAR = timedelta(hours=1)
# Acima disso numa sincronização, a ESPN provavelmente errou: nada é apagado.
LIMITE_DE_EXCLUSOES = 10

# Confrontos com horário confirmado na última sincronização completa (só em memória).
confrontos_confirmados = frozenset()
# Primeira detecção de cada adiamento: (jogos.id, sem nova data) -> data e hora (só em memória).
deteccoes_de_adiamento = {}
# Avisos de adiamento que continuam valendo, para não repeti-los no log: (jogos.id, motivo).
avisos_de_adiamento = frozenset()


def get_db_connection():
    conn = sqlite3.connect(CAMINHO_QUACK_BET)
    return conn, conn.cursor()


def setup_quack_bet_database():
    conn, cursor = get_db_connection()

    try:
        _criar_tabelas(cursor)
        _criar_coluna_rodada(cursor)
        conn.commit()
    finally:
        conn.close()


def _criar_tabelas(cursor):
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
            message_id TEXT,
            rodada INTEGER
        );

        CREATE TABLE IF NOT EXISTS palpites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            jogo_id INTEGER,
            palpite TEXT,
            FOREIGN KEY (jogo_id) REFERENCES jogos(id)
        );
    """)


def _criar_coluna_rodada(cursor):
    """Acrescenta jogos.rodada a um banco criado antes da coluna; os jogos ficam sem rodada."""
    cursor.execute("PRAGMA table_info(jogos)")
    if "rodada" not in [coluna[1] for coluna in cursor.fetchall()]:
        cursor.execute("ALTER TABLE jogos ADD COLUMN rodada INTEGER")


emoji_para_palpite = {
    '1️⃣': '1',   # emoji número 1 salva string "1"
    '🇪': 'E',   # emoji da letra E salva string "E"
    '2️⃣': '2',   # emoji número 2 salva string "2"
}


async def ler_palpites_mensagem(bot, message_id):
    """Lê os palpites atuais das reações de um jogo postado, sem gravar nada.

    Retorna [(user_id, palpite)]. Lança exceção se a mensagem não puder ser lida.
    """
    channel = bot.get_channel(int(QUACK_BOT_CHANNEL_ID)) if QUACK_BOT_CHANNEL_ID else None
    if channel is None:
        raise RuntimeError("Canal do Quack Bot não encontrado.")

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

def _agora():
    return datetime.now(ZoneInfo("America/Sao_Paulo")).strftime(FORMATO_DATA)


def _confronto(clube_casa, clube_visitante):
    """Identifica o jogo no campeonato. Texto: o banco guarda TEXT e a ESPN entrega int."""
    return str(clube_casa), str(clube_visitante)


def horario_confirmado(temporada, status, clube_casa, clube_visitante):
    """Se o horário do jogo pode ser mostrado como certo.

    Só é falso para jogo apenas cadastrado (status 0) da temporada ativa cujo confronto
    não veio confirmado na última sincronização. Só consulta a memória.
    """
    if temporada != TEMPORADA_QUACK_BET or status != STATUS_CADASTRADO:
        return True

    return _confronto(clube_casa, clube_visitante) in confrontos_confirmados


def _buscar_jogos_da_temporada():
    """Jogos da ESPN que podem ser gravados no banco da temporada ativa, e os confrontos adiados.

    Levanta ValueError se algum clube não estiver no cadastro da temporada.
    """
    jogos = []
    lista, adiados = get_lista_jogos(TEMPORADA_QUACK_BET)
    for jogo in lista:
        if temporada_do_jogo(jogo["partida_data"]) != TEMPORADA_QUACK_BET:
            print(
                f"[sincronizacao] AVISO: partida {jogo['partida_id']} em {jogo['partida_data']} "
                f"não é de {TEMPORADA_QUACK_BET}; ignorada."
            )
            continue
        jogos.append(jogo)

    ids_clubes = [jogo[lado] for jogo in jogos for lado in ("clube_casa_id", "clube_visitante_id")]
    sem_cadastro = clubes_sem_cadastro(ids_clubes, TEMPORADA_QUACK_BET)
    if sem_cadastro:
        raise ValueError(
            f"Clubes sem cadastro em {arquivo_times(TEMPORADA_QUACK_BET)}: {sem_cadastro}. Nada foi gravado."
        )

    return jogos, adiados


def _jogos_do_banco_por_confronto(cursor):
    cursor.execute("""
        SELECT id, partida_id, partida_data, status, clube_casa, clube_visitante, message_id, rodada
        FROM jogos
    """)
    colunas = [coluna[0] for coluna in cursor.description]

    jogos = {}
    for linha in cursor.fetchall():
        jogo = dict(zip(colunas, linha))
        jogos.setdefault(_confronto(jogo["clube_casa"], jogo["clube_visitante"]), []).append(jogo)

    return jogos


def _ler_data(texto):
    return datetime.strptime(texto, FORMATO_DATA)


def _passa_da_tolerancia(jogo_banco, jogo_espn):
    """Se a data da ESPN é posterior à do banco em mais dias que a tolerância."""
    dias = (_ler_data(jogo_espn["partida_data"]).date() - _ler_data(jogo_banco["partida_data"]).date()).days
    return dias > DIAS_DE_TOLERANCIA_ADIAMENTO


def _data_a_gravar(jogo_banco, jogo_espn, agora):
    """Data nova da ESPN, com as exceções dos jogos que já têm palpites.

    Adiamento acima da tolerância mantém a data (quem trata é a exclusão). No jogo postado,
    também mantém quando mudar reabriria ou fecharia os palpites à toa.
    """
    atual, nova = jogo_banco["partida_data"], jogo_espn["partida_data"]
    if jogo_banco["status"] not in STATUS_COM_PALPITES or nova == atual:
        return nova
    if _passa_da_tolerancia(jogo_banco, jogo_espn):
        return atual
    if jogo_banco["status"] != STATUS_POSTADO:
        return nova

    motivo = None
    if jogo_espn["iniciado"] and nova > atual:
        motivo = "a partida já começou ou terminou"
    elif not jogo_espn["horario_confirmado"] and nova <= agora:
        motivo = "o horário novo não está confirmado e já passou"

    if not motivo:
        return nova

    print(
        f"[sincronizacao] AVISO: jogo id={jogo_banco['id']} mantém a data {atual} "
        f"(ESPN: {nova}), porque {motivo}."
    )
    return atual


def _atualizar_jogo(cursor, jogo_banco, jogo_espn, agora):
    """Atualiza partida_id e partida_data de um jogo com status 0 ou 1, e a data no status 2.

    No status 2 o ID não muda, para continuar igual ao da mensagem de encerramento.
    Devolve o jogo alterado (com os valores anteriores) ou None se nada mudou.
    """
    if jogo_banco["status"] not in (STATUS_CADASTRADO, *STATUS_COM_PALPITES):
        return None

    partida_id = jogo_espn["partida_id"]
    if jogo_banco["status"] == STATUS_ENCERRADO:
        if jogo_espn["duplicado"]:
            return None
        partida_id = jogo_banco["partida_id"]

    partida_data = _data_a_gravar(jogo_banco, jogo_espn, agora)
    if (partida_id, partida_data) == (jogo_banco["partida_id"], jogo_banco["partida_data"]):
        return None

    cursor.execute("""
        UPDATE jogos
        SET partida_id = ?,
            partida_data = ?
        WHERE id = ? AND status IN (0, 1, 2)
    """, (partida_id, partida_data, jogo_banco["id"]))

    if cursor.rowcount != 1:
        raise ValueError(f"Jogo id={jogo_banco['id']} não pôde ser atualizado (status mudou).")

    return {
        **jogo_banco,
        "partida_id": partida_id,
        "partida_data": partida_data,
        "partida_id_anterior": jogo_banco["partida_id"],
        "partida_data_anterior": jogo_banco["partida_data"],
    }


def _conferir_ids_unicos(cursor, partida_ids):
    """Levanta ValueError se algum ID gravado agora ficou em mais de um jogo."""
    for partida_id in partida_ids:
        cursor.execute("SELECT COUNT(*) FROM jogos WHERE partida_id = ?", (partida_id,))
        if cursor.fetchone()[0] > 1:
            raise ValueError(f"O ID {partida_id} já pertence a outro jogo. Nada foi gravado.")


def _inserir_jogo(cursor, jogo_espn, confronto):
    cursor.execute("""
        INSERT INTO jogos (
            partida_id,
            partida_data,
            clube_casa,
            clube_visitante,
            rodada
        ) VALUES (?, ?, ?, ?, ?)
    """, (
        jogo_espn["partida_id"],
        jogo_espn["partida_data"],
        *confronto,
        rodada_do_jogo(*confronto, TEMPORADA_QUACK_BET),
    ))


def _motivo_para_nao_apagar(jogo_espn, agora):
    """Por que um jogo remarcado para longe ainda não pode ser apagado, ou None."""
    if _ler_data(jogo_espn["partida_data"]) < _ler_data(agora) + ANTECEDENCIA_MINIMA_PARA_APAGAR:
        return "a nova data já passou ou está a menos de 1 hora; um quack mod precisa decidir"
    if not jogo_espn["horario_confirmado"]:
        return "o novo horário não está confirmado"
    return None


def _candidatos_a_exclusao(jogos, adiados, jogos_do_banco, agora):
    """Jogos com palpites que o adiamento manda apagar.

    Devolve ([(jogo do banco, jogo da ESPN ou None se não há nova data)],
    {(jogos.id, motivo): texto do aviso} dos adiados que ainda não podem ser apagados).
    """
    da_espn = [(_confronto(j["clube_casa_id"], j["clube_visitante_id"]), j) for j in jogos]
    da_espn += [(_confronto(*adiado), None) for adiado in adiados]

    candidatos, avisos = [], {}
    for confronto, jogo_espn in da_espn:
        existentes = jogos_do_banco.get(confronto, [])
        if len(existentes) != 1 or existentes[0]["status"] not in STATUS_COM_PALPITES:
            continue

        jogo_banco = existentes[0]
        if jogo_espn:
            if jogo_espn["duplicado"] or not _passa_da_tolerancia(jogo_banco, jogo_espn):
                continue
            motivo = _motivo_para_nao_apagar(jogo_espn, agora)
            if motivo:
                avisos[(jogo_banco["id"], motivo)] = (
                    f"[adiamento] AVISO: jogo id={jogo_banco['id']} mantém a data {jogo_banco['partida_data']} "
                    f"(ESPN: {jogo_espn['partida_data']}), porque {motivo}."
                )
                continue

        candidatos.append((jogo_banco, jogo_espn))

    return candidatos, avisos


def _confirmar_exclusoes(candidatos, agora):
    """Separa os candidatos já vistos há tempo suficiente.

    Devolve (a apagar, detecções a guardar). Quem deixou de ser candidato sai das detecções.
    """
    deteccoes, a_apagar = {}, []
    for jogo_banco, jogo_espn in candidatos:
        chave = (jogo_banco["id"], jogo_espn is None)
        deteccoes[chave] = deteccoes_de_adiamento.get(chave, agora)
        if _ler_data(agora) - _ler_data(deteccoes[chave]) >= INTERVALO_ENTRE_DETECCOES:
            a_apagar.append((jogo_banco, jogo_espn))

    if len(a_apagar) > LIMITE_DE_EXCLUSOES:
        print(
            f"[adiamento] AVISO: {len(a_apagar)} jogos para apagar, acima do limite de "
            f"{LIMITE_DE_EXCLUSOES}; nenhum foi apagado."
        )
        a_apagar = []

    return a_apagar, deteccoes


def _guardar_copia(registro):
    """Acrescenta o registro ao arquivo e só volta com ele no disco."""
    with open(CAMINHO_PALPITES_APAGADOS, "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
        arquivo.flush()
        os.fsync(arquivo.fileno())


def _apagar_jogo(cursor, jogo_banco, jogo_espn, agora):
    """Guarda a cópia, apaga o jogo e os palpites e recadastra se houver nova data.

    Não faz commit. Devolve os dados do jogo apagado.
    """
    jogo_id = jogo_banco["id"]
    cursor.execute("SELECT * FROM jogos WHERE id = ?", (jogo_id,))
    colunas = [coluna[0] for coluna in cursor.description]
    linha = dict(zip(colunas, cursor.fetchone()))
    cursor.execute("SELECT user_id, palpite FROM palpites WHERE jogo_id = ?", (jogo_id,))
    palpites = cursor.fetchall()

    _guardar_copia({"apagado_em": agora, "jogo": linha, "palpites": palpites})

    cursor.execute("DELETE FROM palpites WHERE jogo_id = ?", (jogo_id,))
    cursor.execute("DELETE FROM jogos WHERE id = ? AND status IN (1, 2)", (jogo_id,))
    if cursor.rowcount != 1:
        raise ValueError(f"Jogo id={jogo_id} não pôde ser apagado (status mudou).")

    if jogo_espn:
        _inserir_jogo(cursor, jogo_espn, _confronto(jogo_banco["clube_casa"], jogo_banco["clube_visitante"]))

    return {
        **jogo_banco,
        "nova_data": jogo_espn["partida_data"] if jogo_espn else None,
        "total_palpites": len(palpites),
    }


def _registrar_no_log(novos, alterados, apagados, avisos):
    for aviso in avisos:
        print(aviso)

    for jogo in apagados:
        temporada = temporada_do_jogo(jogo["partida_data"])
        print(
            f"[adiamento] APAGADO jogo id={jogo['id']} ({nome_clube(jogo['clube_casa'], temporada)} x "
            f"{nome_clube(jogo['clube_visitante'], temporada)}), status={jogo['status']}, "
            f"partida_data {jogo['partida_data']} -> {jogo['nova_data'] or 'sem data'}, "
            f"palpites apagados: {jogo['total_palpites']}"
        )

    for jogo in alterados:
        print(
            f"[sincronizacao] jogo id={jogo['id']} status={jogo['status']} "
            f"partida_id {jogo['partida_id_anterior']} -> {jogo['partida_id']}, "
            f"partida_data {jogo['partida_data_anterior']} -> {jogo['partida_data']}"
        )
    print(f'NOVOS JOGOS CATALOGADOS - {novos}')


def _atualizar_memoria(jogos, deteccoes, avisos):
    """Guarda o que a sincronização gravada deixa em memória.

    Devolve os textos dos avisos de adiamento que ainda não foram para o log.
    """
    global confrontos_confirmados, deteccoes_de_adiamento, avisos_de_adiamento

    confrontos_confirmados = frozenset(
        _confronto(jogo["clube_casa_id"], jogo["clube_visitante_id"])
        for jogo in jogos
        if jogo["horario_confirmado"]
    )
    deteccoes_de_adiamento = deteccoes
    avisos_novos = [texto for chave, texto in avisos.items() if chave not in avisos_de_adiamento]
    avisos_de_adiamento = frozenset(avisos)

    return avisos_novos


def catalogar_novos_jogos():
    """Sincroniza o banco com a ESPN numa única transação.

    Insere os jogos novos, atualiza partida_id e partida_data (status 0 a 2) e apaga os
    jogos com palpites que foram adiados. Devolve (quantidade de novos, lista dos
    alterados, lista dos apagados). Levanta exceção sem gravar nada no banco se a ESPN
    falhar ou os dados não puderem ser gravados.
    Chamada bloqueante: use em asyncio.to_thread.
    """
    jogos, adiados = _buscar_jogos_da_temporada()
    novos = 0
    alterados = []
    ids_gravados = []

    conn, cursor = get_db_connection()
    try:
        cursor.execute("BEGIN IMMEDIATE")
        jogos_do_banco = _jogos_do_banco_por_confronto(cursor)
        agora = _agora()

        candidatos, avisos = _candidatos_a_exclusao(jogos, adiados, jogos_do_banco, agora)
        a_apagar, deteccoes = _confirmar_exclusoes(candidatos, agora)
        ids_a_apagar = {jogo_banco["id"] for jogo_banco, _ in a_apagar}

        for jogo in jogos:
            confronto = _confronto(jogo["clube_casa_id"], jogo["clube_visitante_id"])
            existentes = jogos_do_banco.get(confronto)

            if not existentes:
                _inserir_jogo(cursor, jogo, confronto)
                ids_gravados.append(jogo["partida_id"])
                novos += 1
            elif len(existentes) > 1:
                print(
                    f"[sincronizacao] AVISO: confronto {confronto[0]} x {confronto[1]} tem mais de um jogo "
                    f"no banco (ids {[j['id'] for j in existentes]}); nenhum foi atualizado."
                )
            elif existentes[0]["id"] not in ids_a_apagar:
                alterado = _atualizar_jogo(cursor, existentes[0], jogo, agora)
                if alterado:
                    alterados.append(alterado)
                    if alterado["partida_id"] != alterado["partida_id_anterior"]:
                        ids_gravados.append(alterado["partida_id"])

        apagados = []
        for jogo_banco, jogo_espn in a_apagar:
            apagados.append(_apagar_jogo(cursor, jogo_banco, jogo_espn, agora))
            if jogo_espn:
                ids_gravados.append(jogo_espn["partida_id"])

        _conferir_ids_unicos(cursor, ids_gravados)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    avisos_novos = _atualizar_memoria(jogos, deteccoes, avisos)

    # O banco já foi gravado: uma falha no log não pode impedir o Cog de editar as mensagens.
    with contextlib.suppress(Exception):
        _registrar_no_log(novos, alterados, apagados, avisos_novos)

    return novos, alterados, apagados


async def processar_palpites(bot):
    guild = bot.guilds[0]
    channel = guild.get_channel(int(QUACK_BOT_CHANNEL_ID))
    
    conn, cursor = get_db_connection()
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    agora_str = agora.strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        SELECT id, partida_id, partida_data, clube_casa, clube_visitante, message_id, rodada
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
        try:
            fechado = await _fechar_jogo(channel, jogo)
        except Exception as e:
            print(f"Erro ao fechar o jogo id={jogo[0]}: {e!r}")
            continue

        if fechado:
            resultado.append(fechado)

    return resultado


async def _fechar_jogo(channel, jogo):
    """Grava os palpites das reações e encerra o jogo. None se a mensagem não puder ser lida."""
    jogo_id, partida_id, partida_data, clube_casa, clube_visitante, message_id, rodada = jogo

    temporada = temporada_do_jogo(partida_data)
    print(
        f'JOGO {jogo_id}/{partida_id} . {partida_data} - '
        f'{nome_clube(clube_casa, temporada)} x {nome_clube(clube_visitante, temporada)}'
    )

    contagem = {'1': 0, 'E': 0, '2': 0}

    try:
        mensagem = await channel.fetch_message(int(message_id))
    except Exception as e:
        print(f"Erro ao buscar mensagem {message_id}: {e}")
        return None

    if not mensagem:
        print(f"Mensagem {message_id} não encontrada.")
        return None

    conn, cursor = get_db_connection()

    # Sem commit (erro no meio), o close descarta os palpites parciais.
    try:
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
    finally:
        conn.close()

    return {
        "partida_id": partida_id,
        "partida_data": partida_data,
        "clube_casa": clube_casa,
        "clube_visitante": clube_visitante,
        "rodada": rodada,
        "palpites": contagem
    }

async def registrar_resultado(partida_id: int, resultado: str):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT id, status, partida_data, clube_casa, clube_visitante,
               palpites_clube_casa, palpites_empate, palpites_clube_visitante, rodada
        FROM jogos
        WHERE partida_id = ?
    """, (partida_id,))
    jogo = cursor.fetchone()

    if not jogo:
        conn.close()
        raise ValueError(f"Jogo com id {partida_id} não encontrado.")

    id, status_atual, partida_data, clube_casa, clube_visitante, pc, pe, pv, rodada = jogo

    if status_atual != 2:
        conn.close()
        raise ValueError(f"Jogo {partida_id} não pode ser atualizado. Status atual: {status_atual}")

    # Pelo ID interno e pelo status: a sincronização pode ter apagado o jogo depois do SELECT.
    cursor.execute("""
        UPDATE jogos
        SET status = 3,
            resultado = ?
        WHERE id = ? AND status = 2
    """, (resultado, id))

    if cursor.rowcount != 1:
        conn.close()
        raise ValueError(f"Jogo {partida_id} mudou durante o registro. Ninguém pontuou.")

    conn.commit()
    conn.close()

    pontuacao = await pontuar_usuarios(id, resultado)

    return {
        "partida_id": partida_id,
        "partida_data": partida_data,
        "clube_casa": clube_casa,
        "clube_visitante": clube_visitante,
        "rodada": rodada,
        "resultado": resultado,
        "acertadores": pontuacao["acertadores"],
        "pontos_distribuidos": pontuacao["pontos_distribuidos"]
    }


def arquivar_jogo(partida_id: int):
    """Arquiva um jogo sem resultado (status 4). Não mexe em palpites, resultado nem usuários.

    Só aceita jogos com status 0, 1 ou 2. Devolve os dados do jogo e o status anterior.
    """
    conn, cursor = get_db_connection()

    try:
        cursor.execute("""
            SELECT id, status, partida_data, clube_casa, clube_visitante, rodada
            FROM jogos
            WHERE partida_id = ?
        """, (partida_id,))
        jogo = cursor.fetchone()

        if not jogo:
            raise ValueError(f"Jogo com id {partida_id} não encontrado.")

        jogo_id, status_anterior, partida_data, clube_casa, clube_visitante, rodada = jogo

        if status_anterior == 3:
            raise ValueError(f"Jogo {partida_id} já finalizado, não pode ser arquivado.")
        if status_anterior == STATUS_ARQUIVADO:
            raise ValueError(f"Jogo {partida_id} já arquivado.")

        cursor.execute("SELECT COUNT(*) FROM palpites WHERE jogo_id = ?", (jogo_id,))
        total_palpites = cursor.fetchone()[0]

        cursor.execute("""
            UPDATE jogos
            SET status = ?
            WHERE id = ? AND status IN (0, 1, 2)
        """, (STATUS_ARQUIVADO, jogo_id))

        if cursor.rowcount != 1:
            conn.rollback()
            raise ValueError(f"Jogo {partida_id} não pôde ser arquivado (status mudou).")

        conn.commit()
    finally:
        conn.close()

    print(
        f"[arquivar_jogo] id interno={jogo_id} partida_id={partida_id} data={partida_data} "
        f"clubes={clube_casa} x {clube_visitante} status anterior={status_anterior} -> {STATUS_ARQUIVADO}"
    )

    return {
        "id": jogo_id,
        "partida_id": partida_id,
        "partida_data": partida_data,
        "clube_casa": clube_casa,
        "clube_visitante": clube_visitante,
        "rodada": rodada,
        "status_anterior": status_anterior,
        "total_palpites": total_palpites,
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


def get_proximos_jogos(limite=15):
    conn, cursor = get_db_connection()
    agora = datetime.now().isoformat(sep=" ", timespec="seconds")

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante, status, rodada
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
            "horario_confirmado": horario_confirmado(TEMPORADA_QUACK_BET, row[4], row[2], row[3]),
            "rodada": row[5],
        }
        for row in rows
    ]

    return jogos


def get_jogos_postagem():
    """Jogos ainda não postados, dentro do prazo e com horário confirmado. Não grava nada."""
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    limite = agora + timedelta(days=DIAS_ANTECEDENCIA_POSTAGEM)

    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante, rodada
        FROM jogos
        WHERE status = 0
          AND message_id IS NULL
          AND partida_data >= ?
          AND partida_data <= ?
        ORDER BY partida_data ASC
    """, (agora.strftime(FORMATO_DATA), limite.strftime(FORMATO_DATA)))

    rows = cursor.fetchall()
    conn.close()

    jogos = []
    for partida_id, partida_data, clube_casa, clube_visitante, rodada in rows:
        if _confronto(clube_casa, clube_visitante) not in confrontos_confirmados:
            temporada = temporada_do_jogo(partida_data)
            print(
                f"[postagem] AVISO: partida {partida_id} ({nome_clube(clube_casa, temporada)} x "
                f"{nome_clube(clube_visitante, temporada)}, {partida_data}) sem horário confirmado; não postada."
            )
            continue

        jogos.append({
            "partida_id": partida_id,
            "partida_data": partida_data,
            "clube_casa_id": clube_casa,
            "clube_visitante_id": clube_visitante,
            "rodada": rodada,
        })

    return jogos


def get_jogo(jogo_id: int):
    """Dados atuais de um jogo pelo ID interno (jogos.id), para montar o embed."""
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante, message_id, rodada
        FROM jogos
        WHERE id = ?
    """, (jogo_id,))

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "partida_id": row[0],
        "partida_data": row[1],
        "clube_casa_id": row[2],
        "clube_visitante_id": row[3],
        "message_id": row[4],
        "rodada": row[5],
    }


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



def get_status_por_confronto(temporada):
    """{(casa_id, visitante_id): [status, ...]} dos jogos da temporada, só para leitura.

    None se o arquivo ou a tabela de jogos não existe (nunca cria nem altera o banco).
    Outro erro do SQLite, como banco travado, é impresso e propagado.
    """
    caminho = caminho_brasileirao(temporada)
    if not caminho.exists():
        return None

    try:
        conn = conectar_somente_leitura(caminho)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM sqlite_master WHERE type = ? AND name = ?", ("table", "jogos"))
            if not cursor.fetchone():
                return None
            cursor.execute("SELECT clube_casa, clube_visitante, status FROM jogos")
            linhas = cursor.fetchall()
        finally:
            conn.close()
    except sqlite3.Error as erro:
        print(f"[quack_banco] erro em get_status_por_confronto: {erro}")
        raise

    status_por_confronto = {}
    for clube_casa, clube_visitante, status in linhas:
        # O banco guarda os clubes como TEXT.
        status_por_confronto.setdefault((int(clube_casa), int(clube_visitante)), []).append(status)
    return status_por_confronto


def get_jogos_por_status(status: int):
    conn, cursor = get_db_connection()

    cursor.execute("""
        SELECT partida_id, partida_data, clube_casa, clube_visitante, status, message_id, rodada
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
            "message_id": row[5],
            "rodada": row[6]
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