"""Registro do resultado de um jogo pelo placar, da ESPN (automático) ou de um quack mod.

O placar é a única informação de resultado: finaliza o jogo, pontua os palpites e vai para a
projeção numa só transação, nos dois bancos. O primeiro resultado registrado é definitivo.
Tudo aqui é bloqueante: use em asyncio.to_thread.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from src.quack_bet import quack_banco
from src.quack_tierlist import tierlist_banco
from src.utils import bancos

ORIGEM_ESPN = "ESPN"
ORIGEM_MANUAL = "manual"

# Nome com que o banco da tierlist é anexado ao dos palpites.
ESQUEMA_TIERLIST = "tierlist"
# Nestes modos o SQLite não garante um commit único entre os dois bancos.
JOURNALS_SEM_ATOMICIDADE = ("wal", "memory", "off")

# Antes disso o jogo não pode ter terminado.
MINIMO_PARA_REGISTRO_MANUAL = timedelta(hours=1, minutes=45)
PRAZO_PARA_AVISO = timedelta(hours=2, minutes=30)
INTERVALO_ENTRE_CONSULTAS = timedelta(minutes=20)

# jogos.id -> (placar da ESPN, quando ele foi visto pela primeira vez). Só em memória.
placares_vistos = {}
# (jogos.id, dia do jogo) dos avisos já enviados. Só em memória.
avisos_enviados = set()


def agora():
    """Horário de Brasília sem fuso, comparável com partida_data."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None)


def _inicio(jogo):
    return datetime.strptime(jogo["partida_data"], quack_banco.FORMATO_DATA)


def calcular_resultado(gols_casa, gols_visitante):
    """'1' (mandante), 'E' (empate) ou '2' (visitante)."""
    if gols_casa > gols_visitante:
        return "1"
    if gols_casa < gols_visitante:
        return "2"
    return "E"


def _buscar_jogos(cursor, condicao, parametros):
    cursor.execute(f"""
        SELECT id, partida_id, partida_data, status, clube_casa, clube_visitante, rodada
        FROM jogos
        WHERE {condicao}
        ORDER BY partida_data, id
    """, parametros)
    colunas = [coluna[0] for coluna in cursor.description]
    return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


def _ler_jogos(condicao, parametros):
    conn = bancos.conectar_somente_leitura(bancos.CAMINHO_QUACK_BET)
    try:
        return _buscar_jogos(conn.cursor(), condicao, parametros)
    finally:
        conn.close()


def _exigir_jogo_unico(cursor, jogo):
    mesmos = _buscar_jogos(
        cursor,
        "partida_id = ? OR (clube_casa = ? AND clube_visitante = ?)",
        (jogo["partida_id"], jogo["clube_casa"], jogo["clube_visitante"]),
    )
    if len(mesmos) > 1:
        raise ValueError(
            f"Há mais de um jogo com o ID {jogo['partida_id']} ou com o mesmo confronto "
            f"(ids internos {[j['id'] for j in mesmos]})."
        )


# ----------------------------------------------------------------------------------
# Registro

def _exigir_transacao_unica(cursor):
    for esquema in ("main", ESQUEMA_TIERLIST):
        cursor.execute(f"PRAGMA {esquema}.journal_mode")
        modo = cursor.fetchone()[0].lower()
        if modo in JOURNALS_SEM_ATOMICIDADE:
            raise ValueError(
                f"O banco {esquema} está em journal {modo}, que não garante a gravação conjunta."
            )


def _gravar_resultado(cursor, jogo_id, gols_casa, gols_visitante):
    """Finaliza o jogo, pontua e grava na projeção. Não faz commit."""
    jogos = _buscar_jogos(cursor, "id = ?", (jogo_id,))
    if not jogos:
        raise ValueError("O jogo não existe mais no banco.")

    jogo = jogos[0]
    if jogo["status"] != quack_banco.STATUS_ENCERRADO:
        raise ValueError(_recusa_por_status(jogo))
    _exigir_jogo_unico(cursor, jogo)

    resultado = calcular_resultado(gols_casa, gols_visitante)
    cursor.execute(
        "UPDATE jogos SET status = ?, resultado = ? WHERE id = ? AND status = ?",
        (quack_banco.STATUS_FINALIZADO, resultado, jogo_id, quack_banco.STATUS_ENCERRADO),
    )
    if cursor.rowcount != 1:
        raise ValueError(f"Jogo {jogo['partida_id']} mudou durante o registro.")

    pontuacao = quack_banco.pontuar_usuarios(cursor, jogo_id, resultado)
    tierlist_banco.gravar_placar_do_registro(
        cursor, ESQUEMA_TIERLIST, bancos.TEMPORADA_TIERLIST, jogo, (gols_casa, gols_visitante)
    )

    return {
        **jogo,
        "status": quack_banco.STATUS_FINALIZADO,
        "gols_casa": gols_casa,
        "gols_visitante": gols_visitante,
        "resultado": resultado,
        **pontuacao,
    }


def registrar(jogo_id, gols_casa, gols_visitante, origem, autor=None):
    """Registra o placar de um jogo com palpites encerrados. É definitivo.

    jogo_id é o ID interno (jogos.id). Grava nos dois bancos ou em nenhum, sem criar
    arquivo. Devolve os dados do jogo, o placar e a pontuação.
    """
    if bancos.TEMPORADA_QUACK_BET != bancos.TEMPORADA_TIERLIST:
        raise ValueError(
            f"O Quack Bet está em {bancos.TEMPORADA_QUACK_BET} e a tierlist em "
            f"{bancos.TEMPORADA_TIERLIST}; o resultado não pode ser registrado."
        )

    conn = bancos.conectar_sem_criar(bancos.CAMINHO_QUACK_BET)
    try:
        cursor = conn.cursor()
        caminho_tierlist = bancos.caminho_tierlist(bancos.TEMPORADA_TIERLIST)
        cursor.execute(
            f"ATTACH DATABASE ? AS {ESQUEMA_TIERLIST}", (bancos.uri_escrita_sem_criar(caminho_tierlist),)
        )
        _exigir_transacao_unica(cursor)
        cursor.execute("BEGIN IMMEDIATE")
        registro = _gravar_resultado(cursor, jogo_id, gols_casa, gols_visitante)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    placares_vistos.pop(jogo_id, None)
    print(
        f"[resultado] jogo id={jogo_id} partida_id={registro['partida_id']} "
        f"placar={gols_casa}x{gols_visitante} origem={origem} por={autor or '-'} "
        f"pontos={registro['pontos_distribuidos']} acertadores={registro['usuarios']}"
    )

    return {**registro, "origem": origem}


# ----------------------------------------------------------------------------------
# Manual

def _recusa_por_status(jogo):
    motivos = {
        quack_banco.STATUS_CADASTRADO: "ainda não foi postado",
        quack_banco.STATUS_POSTADO: "ainda está com os palpites abertos",
        quack_banco.STATUS_FINALIZADO: "já tem resultado registrado, que é definitivo",
        quack_banco.STATUS_ARQUIVADO: "está arquivado",
    }
    motivo = motivos.get(jogo["status"], f"está com status {jogo['status']}")
    return f"Jogo {jogo['partida_id']} {motivo}."


def validar_manual(partida_id, gols_casa, gols_visitante):
    """Confere, sem gravar, se o registro manual pode ser feito agora.

    Devolve o jogo com o placar e o resultado calculado, ou levanta ValueError com o motivo.
    """
    if gols_casa < 0 or gols_visitante < 0:
        raise ValueError("Os gols não podem ser negativos.")

    conn = bancos.conectar_somente_leitura(bancos.CAMINHO_QUACK_BET)
    try:
        cursor = conn.cursor()
        jogos = _buscar_jogos(cursor, "partida_id = ?", (partida_id,))
        if not jogos:
            raise ValueError(f"Jogo com id {partida_id} não encontrado.")

        jogo = jogos[0]
        _exigir_jogo_unico(cursor, jogo)
    finally:
        conn.close()

    if jogo["status"] != quack_banco.STATUS_ENCERRADO:
        raise ValueError(_recusa_por_status(jogo))

    liberado_em = _inicio(jogo) + MINIMO_PARA_REGISTRO_MANUAL
    if agora() < liberado_em:
        raise ValueError(
            f"Jogo {partida_id} só pode ter o resultado registrado a partir de "
            f"{liberado_em:%d/%m/%Y %H:%M}."
        )

    return {
        **jogo,
        "gols_casa": gols_casa,
        "gols_visitante": gols_visitante,
        "resultado": calcular_resultado(gols_casa, gols_visitante),
    }


# ----------------------------------------------------------------------------------
# Automático

def _motivo_sem_placar(jogo, evento, adiado_sem_data):
    """Por que a consulta atual não traz um placar que valha para o jogo, ou None."""
    if evento is None:
        if adiado_sem_data:
            return "a ESPN adiou o jogo, sem nova data"
        return "o jogo não veio na resposta da ESPN"
    if evento["duplicado"]:
        return "a ESPN tem mais de um evento para este confronto"
    if quack_banco.passa_da_tolerancia(jogo, evento):
        return (
            f"a ESPN adiou o jogo para {evento['partida_data']}; um quack mod precisa "
            "registrar o resultado na mão ou usar /arquivar_jogo"
        )
    if not evento["encerrado"]:
        if evento["finalizado_na_espn"]:
            return f"a ESPN encerrou o jogo com a situação {evento['situacao']}, que o bot não aceita"
        return f"a ESPN ainda não encerrou o jogo (situação {evento['situacao']})"
    if evento["placar_casa"] is None or evento["placar_visitante"] is None:
        return "a ESPN encerrou o jogo sem um placar válido"
    return None


def _conferir(jogo, leitura, falha, momento):
    """Devolve (placar pronto para registrar ou None, motivo para aviso ou None).

    Só há placar depois de duas consultas iguais com o intervalo mínimo. Consulta que
    falhou não conta nem zera.
    """
    if leitura is None:
        return None, f"a consulta à ESPN falhou ({falha})"

    eventos, adiados = leitura
    confronto = tierlist_banco.chave_confronto(jogo["clube_casa"], jogo["clube_visitante"])
    evento = eventos.get(confronto)

    motivo = _motivo_sem_placar(jogo, evento, confronto in adiados)
    if motivo:
        placares_vistos.pop(jogo["id"], None)
        return None, motivo

    placar = (evento["placar_casa"], evento["placar_visitante"])
    visto = placares_vistos.get(jogo["id"])
    if visto is None or visto[0] != placar:
        placares_vistos[jogo["id"]] = (placar, momento)
        if visto is None:
            return None, None
        anterior = "x".join(str(gols) for gols in visto[0])
        return None, f"o placar da ESPN mudou entre as consultas ({anterior} para {placar[0]}x{placar[1]})"

    if momento - visto[1] < INTERVALO_ENTRE_CONSULTAS:
        return None, None

    return placar, None


def _indexar(leitura):
    """(jogos, adiados) da ESPN indexados pelo confronto, ou None se não houve consulta."""
    if leitura is None:
        return None

    jogos, adiados = leitura
    eventos = {
        tierlist_banco.chave_confronto(j["clube_casa_id"], j["clube_visitante_id"]): j
        for j in jogos
    }
    return eventos, {tierlist_banco.chave_confronto(*adiado) for adiado in adiados}


def _chave_aviso(jogo):
    return jogo["id"], str(jogo["partida_data"])[:10]


def _processar_jogo(jogo, leitura, falha, momento):
    """Devolve (registro feito ou None, motivo para aviso ou None)."""
    placar, motivo = _conferir(jogo, leitura, falha, momento)
    if placar is None:
        return None, motivo

    try:
        return registrar(jogo["id"], *placar, ORIGEM_ESPN), None
    except Exception as e:
        print(f"[resultado] ERRO ao registrar o jogo id={jogo['id']}: {e!r}")
        return None, f"erro ao gravar o resultado ({e})"


def processar_resultados(leitura, falha=None):
    """Registra os resultados que a consulta do ciclo confirmou e escolhe os jogos a avisar.

    leitura: (jogos, adiados) lidos da ESPN neste ciclo, ou None se a sincronização falhou
    (falha é o erro). Devolve (registros feitos, avisos ainda não enviados), cada aviso com
    "chave", "jogo" e "motivo".
    """
    momento = agora()
    leitura = _indexar(leitura)
    jogos = _ler_jogos("status = ?", (quack_banco.STATUS_ENCERRADO,))

    for jogo_id in placares_vistos.keys() - {jogo["id"] for jogo in jogos}:
        del placares_vistos[jogo_id]

    registros, avisos = [], []
    for jogo in jogos:
        try:
            registro, motivo = _processar_jogo(jogo, leitura, falha, momento)
            if registro:
                registros.append(registro)
            elif (
                motivo
                and _chave_aviso(jogo) not in avisos_enviados
                and momento - _inicio(jogo) >= PRAZO_PARA_AVISO
            ):
                avisos.append({"chave": _chave_aviso(jogo), "jogo": jogo, "motivo": motivo})
        except Exception as e:
            print(f"[resultado] ERRO ao conferir o jogo id={jogo['id']}: {e!r}")

    return registros, avisos


def marcar_avisados(avisos):
    """Chamar só depois de o aviso ser enviado."""
    avisos_enviados.update(aviso["chave"] for aviso in avisos)
