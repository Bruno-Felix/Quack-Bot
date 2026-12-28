"""Consultas das páginas de projeção e de votos (banco da tierlist, somente leitura)."""
import sqlite3
import unicodedata
from collections import defaultdict

from markupsafe import Markup

from src.quack_tierlist.marcas import PRIMEIRA_TEMPORADA_VOTOS, calcular_marcas, tiers_da_tabela
from src.quack_tierlist.projecao import NOMES_TIERS, calcular_projecao
from src.quack_tierlist.tierlist_banco import get_dados_votacao, get_votacoes_fechadas
from src.site.consultas import montar_clube
from src.utils import bancos


def get_db_connection(temporada):
    # Somente leitura: o site nunca escreve (nem cria) o banco da tierlist.
    conn = bancos.conectar_somente_leitura(bancos.caminho_tierlist(temporada))
    conn.row_factory = sqlite3.Row
    return conn, conn.cursor()


def get_projecao(temporada):
    """Tabela dos clubes e jogos de cada um na temporada, com realizado, projeção e simulação.

    Retorna None se o banco ainda não existe ou não tem jogos da temporada.
    """
    try:
        conn, cursor = get_db_connection(temporada)
    except sqlite3.OperationalError:
        return None

    try:
        cursor.execute("""
            SELECT partida_id, rodada, partida_data, clube_casa_id, clube_visitante_id,
                   placar_casa, placar_visitante, atualizado_em
            FROM partidas WHERE temporada = ?
        """, (temporada,))
        partidas = [dict(row) for row in cursor.fetchall()]
        if not partidas:
            return None

        cursor.execute("""
            SELECT id, rodada_referencia, fechada_em FROM votacoes
            WHERE temporada = ? AND status = 'fechada'
            ORDER BY fechada_em
        """, (temporada,))
        votacoes = [dict(row) for row in cursor.fetchall()]

        tierlists = []
        for votacao in votacoes:
            cursor.execute(
                "SELECT clube_id, tier, media, posicao FROM tierlists WHERE votacao_id = ? ORDER BY posicao",
                (votacao["id"],),
            )
            clubes = [dict(row) for row in cursor.fetchall()]
            cursor.execute("SELECT COUNT(DISTINCT user_id) FROM votos WHERE votacao_id = ?", (votacao["id"],))
            tierlists.append({
                **votacao,
                "votantes": cursor.fetchone()[0],
                "clubes": clubes,
                "tiers": {c["clube_id"]: c["tier"] for c in clubes},
            })
    except sqlite3.OperationalError:
        # Banco criado, mas sem as tabelas ainda.
        return None
    finally:
        conn.close()

    clubes = calcular_projecao(partidas, tierlists)
    escudos = {clube_id: montar_clube(clube_id, temporada) for clube_id in clubes}

    for clube_id, dados in clubes.items():
        dados["clube"] = escudos[clube_id]
        for jogo in dados["jogos"]:
            jogo["adversario"] = escudos[jogo["adversario_id"]]

    atual = tierlists[-1] if tierlists else None
    tierlist = None
    if atual:
        tierlist = {
            "rodada_referencia": atual["rodada_referencia"],
            "fechada_em": atual["fechada_em"],
            "votantes": atual["votantes"],
            "tiers": [
                {
                    "tier": tier,
                    "nome": nome,
                    "clubes": [
                        {**escudos[c["clube_id"]], "media": c["media"]}
                        for c in atual["clubes"] if c["tier"] == tier and c["clube_id"] in escudos
                    ],
                }
                for tier, nome in NOMES_TIERS.items()
            ],
        }

    resultado = {
        "temporada": temporada,
        "atualizado_em": max((p["atualizado_em"] or "" for p in partidas), default=None),
        "jogos_disputados": sum(1 for p in partidas if p["placar_casa"] is not None),
        "total_jogos": len(partidas),
        "primeira_partida": min((p["partida_data"] for p in partidas if p["partida_data"]), default=None),
        "tierlists_fechadas": len(tierlists),
        "tierlist": tierlist,
        "nomes_tiers": NOMES_TIERS,
        # Chaves em texto para o JSON e para a URL.
        "clubes": {str(clube_id): dados for clube_id, dados in clubes.items()},
    }
    if temporada >= PRIMEIRA_TEMPORADA_VOTOS:
        resultado["acertos_servidor"] = marcar_no_tier(clubes, partidas)
    return resultado


def marcar_no_tier(clubes, partidas):
    """Preenche "no_tier" em cada clube: a posição real está na faixa do tier do servidor.

    Retorna o total de times no tier. Sem tierlist fechada ou sem a tabela (algum
    time sem jogar), não há marcas: "no_tier" e o total ficam None.
    """
    tem_tierlist = any(c["tier"] is not None for c in clubes.values())
    tiers_reais = tiers_da_tabela(partidas) if tem_tierlist else None

    if tiers_reais is None:
        for dados in clubes.values():
            dados["no_tier"] = None
        return None

    for clube_id, dados in clubes.items():
        dados["no_tier"] = clube_id in tiers_reais and dados["tier"] == tiers_reais[clube_id]
    return sum(c["no_tier"] for c in clubes.values())


def get_votos(temporada, votacao_id):
    """Marcas e placares de uma votação fechada, com as pessoas na ordem do ranking.

    Retorna None se a votação não existe ou não está fechada.
    """
    dados = get_dados_votacao(temporada, votacao_id)
    if not dados:
        return None

    marcas = calcular_marcas(dados["votos"], dados["tiers_servidor"], dados["partidas"], dados["fechada_em"])
    return {**marcas, "pessoas": list(marcas["pessoas"].values())}


def _chave_nome(nome):
    """Ordem alfabética sem diferenciar acentos nem maiúsculas."""
    decomposto = unicodedata.normalize("NFKD", nome)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()


def ordenar_ranking(pessoas):
    """Ordem do ranking com os empatados em ordem alfabética (pessoas já com "membro")."""
    return sorted(pessoas, key=lambda p: (p["posicao"], _chave_nome(p["membro"]["nome"])))


def montar_tierlist_pessoa(pessoa, temporada):
    """Voto da pessoa separado por tier, com escudo e marcas, em ordem alfabética."""
    clubes = sorted(
        ({**montar_clube(clube_id, temporada), **voto} for clube_id, voto in pessoa["clubes"].items()),
        key=lambda c: _chave_nome(c["nome"]),
    )
    return [
        {"tier": tier, "nome": nome, "clubes": [c for c in clubes if c["tier"] == tier]}
        for tier, nome in NOMES_TIERS.items()
    ]


def montar_grafico(clube):
    """Séries acumuladas para o gráfico do clube.

    Eixo: jogos disputados (por data) e depois os que faltam. Realizado e projetado
    vão até o último jogo disputado; projeção final e simulação final continuam dali
    até o fim, partindo do realizado.
    """
    jogados = [j for j in clube["jogos"] if j["jogado"]]
    futuros = [j for j in clube["jogos"] if not j["jogado"]]
    tem_projecao = clube["projecao_final"] is not None
    por_jogo = clube["pontos"] / len(jogados) if jogados else None

    rotulos, realizado, projetado, diferencas, projecao, simulacao = [], [], [], [], [], []
    # Por jogo (para o tooltip): placar, pontos reais e pontos previstos pela regra.
    detalhes = []
    acumulado_real = acumulado_previsto = 0

    for jogo in jogados:
        acumulado_real += jogo["pontos"]
        rotulos.append(f"{jogo['adversario']['nome']} ({jogo['mando']})")
        detalhes.append({
            "placar": f"{jogo['gols_pro']} x {jogo['gols_contra']}" if jogo["jogado"] else None,
            "pontos": jogo["pontos"],
            "previsto": jogo["previsto"],
        })
        realizado.append(acumulado_real)
        if tem_projecao:
            acumulado_previsto += jogo["previsto"]
            projetado.append(acumulado_previsto)
            diferencas.append(acumulado_real - acumulado_previsto)
        else:
            projetado.append(None)
            diferencas.append(None)
        projecao.append(None)
        simulacao.append(None)

    # As linhas tracejadas começam no último ponto realizado.
    if jogados:
        projecao[-1] = acumulado_real if tem_projecao else None
        simulacao[-1] = acumulado_real

    acumulado_projecao = acumulado_simulacao = acumulado_real
    for jogo in futuros:
        rotulos.append(f"{jogo['adversario']['nome']} ({jogo['mando']})")
        detalhes.append({
            "placar": f"{jogo['gols_pro']} x {jogo['gols_contra']}" if jogo["jogado"] else None,
            "pontos": jogo["pontos"],
            "previsto": jogo["previsto"],
        })
        realizado.append(None)
        projetado.append(None)
        diferencas.append(None)
        if tem_projecao:
            acumulado_projecao += jogo["previsto"]
            projecao.append(acumulado_projecao)
        else:
            projecao.append(None)
        if por_jogo is not None:
            acumulado_simulacao += por_jogo
            simulacao.append(round(acumulado_simulacao, 1))
        else:
            simulacao.append(None)

    return {
        "rotulos": rotulos,
        "realizado": realizado,
        "projetado": projetado,
        "diferencas": diferencas,
        "projecao_final": projecao,
        "simulacao_final": simulacao,
        "detalhes": detalhes,
    }


# ----------------------------------------------------------------------------------
# Leituras (frases automáticas da página do clube)

JOGOS_FASE_RECENTE = 5


def _sinal(n):
    if n > 0:
        return f"+{n}"
    if n < 0:
        return f"−{abs(n)}"
    return "0"


def _pts(n):
    return f"{n} {'ponto' if n == 1 else 'pontos'}"


def _b(texto):
    return Markup("<strong>{}</strong>").format(texto)


def _jogo(j, prefixo=""):
    return Markup('<a href="{}/projecao/{}">{}</a> ({}) {} x {}').format(
        prefixo, j["adversario"]["id"], j["adversario"]["nome"], j["mando"], j["gols_pro"], j["gols_contra"]
    )


def _lista(itens):
    itens = list(itens)
    if len(itens) == 1:
        return itens[0]
    return Markup(", ").join(itens[:-1]) + Markup(" e ") + itens[-1]


def _tier(tier, nomes_tiers):
    return f"tier {tier} ({nomes_tiers[tier]})"


def acerto_medio_regra(clubes):
    """Fração dos jogos disputados em que a regra acertou o resultado (todos os clubes)."""
    jogos = [j for c in clubes.values() for j in c["jogos"] if j["jogado"] and j["previsto"] is not None]
    return sum(j["pontos"] == j["previsto"] for j in jogos) / len(jogos) if jogos else None


def gerar_leituras(clube, nomes_tiers, acerto_medio, prefixo=""):
    """Frases sobre o desempenho do clube em relação à projeção (lista de {titulo, texto}).

    `prefixo` é o da temporada na URL ("" ou "/2026"), usado nos links dos adversários.
    """
    jogados = [j for j in clube["jogos"] if j["jogado"]]
    if not jogados:
        return []

    leituras = []
    adicionar = lambda titulo, texto: leituras.append({"titulo": titulo, "texto": Markup(texto)})
    link_jogo = lambda j: _jogo(j, prefixo)

    tem_projecao = clube["projetado_ate_agora"] is not None
    encerrado = clube["jogos_disputados"] == clube["total_jogos"]
    tier = clube["tier"]

    if tem_projecao:
        # 1. Resumo
        dif = clube["diferenca"]
        verbo = "Terminou" if encerrado else "Está"
        if dif == 0:
            inicio = Markup("{} {}").format(verbo, _b("exatamente no projetado"))
        else:
            inicio = Markup("{} {} {} do projetado").format(verbo, _b(_pts(abs(dif))), "acima" if dif > 0 else "abaixo")
        adicionar("Resumo", Markup("{}: {} realizados contra {} projetados para um {}.").format(
            inicio, clube["pontos"], clube["projetado_ate_agora"], _tier(tier, nomes_tiers)))

        # 2. Contra cada tier
        por_tier = defaultdict(lambda: {"real": 0, "previsto": 0, "jogos": 0})
        for j in jogados:
            t = por_tier[j["tier_adversario"]]
            t["real"] += j["pontos"]
            t["previsto"] += j["previsto"]
            t["jogos"] += 1

        def trecho(t):
            d = por_tier[t]
            return Markup("contra o tier {} ({}: {} de {} previstos)").format(
                t, _b(_sinal(d["real"] - d["previsto"])), d["real"], d["previsto"])

        melhor = max(por_tier, key=lambda t: por_tier[t]["real"] - por_tier[t]["previsto"])
        pior = min(por_tier, key=lambda t: por_tier[t]["real"] - por_tier[t]["previsto"])
        partes = []
        if por_tier[melhor]["real"] > por_tier[melhor]["previsto"]:
            partes.append(Markup("mais {}").format(trecho(melhor)))
        if por_tier[pior]["real"] < por_tier[pior]["previsto"]:
            partes.append(Markup("menos {}").format(trecho(pior)))
        if partes:
            adicionar("Por tier do adversário", Markup("Rendeu {}.").format(Markup(" e ").join(partes)))
        else:
            adicionar("Por tier do adversário", "Fez exatamente o previsto contra todos os tiers.")

        # 3. Casa x fora
        lados = []
        for mando, nome in (("C", "Em casa"), ("F", "Fora")):
            js = [j for j in jogados if j["mando"] == mando]
            if js:
                real = sum(j["pontos"] for j in js)
                prev = sum(j["previsto"] for j in js)
                lados.append(Markup("{}: {} de {} previstos ({}).").format(nome, real, prev, _b(_sinal(real - prev))))
        adicionar("Casa x fora", Markup(" ").join(lados))

        # 4. Surpresas
        surpresas = [j for j in jogados if j["previsto"] == 0 and j["pontos"] == 3]
        if surpresas:
            adicionar("Surpresas", Markup("Venceu onde a regra previa derrota: {}.").format(_lista(map(link_jogo, surpresas))))
        else:
            adicionar("Surpresas", "Nenhuma vitória em jogo com derrota prevista.")

        # 5. Tropeços
        tropecos = [j for j in jogados if j["previsto"] == 3 and j["pontos"] == 0]
        if tropecos:
            adicionar("Tropeços", Markup("Perdeu onde a regra previa vitória: {}.").format(_lista(map(link_jogo, tropecos))))
        else:
            adicionar("Tropeços", "Não perdeu nenhum jogo em que a regra previa vitória.")

        # 6. Fase recente
        if len(jogados) >= 3:
            ultimos = jogados[-JOGOS_FASE_RECENTE:]
            real = sum(j["pontos"] for j in ultimos)
            prev = sum(j["previsto"] for j in ultimos)
            sequencia = " ".join({3: "V", 1: "E", 0: "D"}[j["pontos"]] for j in ultimos)
            adicionar("Fase recente", Markup("Nos últimos {} jogos ({}): {} de {} previstos ({}).").format(
                len(ultimos), sequencia, real, prev, _b(_sinal(real - prev))))

        # 7. Melhor e pior momento (diferença acumulada)
        if len(jogados) >= 2:
            acumulado, pico, vale = 0, None, None
            for j in jogados:
                acumulado += j["pontos"] - j["previsto"]
                if pico is None or acumulado > pico[0]:
                    pico = (acumulado, j)
                if vale is None or acumulado < vale[0]:
                    vale = (acumulado, j)

            def momento(valor, j):
                quando = f", em {j['partida_data'][8:10]}/{j['partida_data'][5:7]}" if j["partida_data"] else ""
                return Markup("{} após {}{}").format(_b(_sinal(valor)), link_jogo(j), quando)

            adicionar("Melhor e pior momento", Markup("Maior vantagem sobre a projeção: {}. Maior desvantagem: {}.").format(
                momento(*pico), momento(*vale)))

        # 8. Acerto da regra
        acertos = sum(j["pontos"] == j["previsto"] for j in jogados)
        media = f"; média dos times: {acerto_medio * 100:.0f}%" if acerto_medio is not None else ""
        adicionar("Acerto da regra", Markup("A regra acertou o resultado em {} de {} jogos ({}{}).").format(
            _b(acertos), len(jogados), f"{acertos / len(jogados) * 100:.0f}%", media))

    # 9. Projeção x simulação
    if encerrado:
        adicionar("Projeção x simulação", "Temporada encerrada: projeção final e simulação já são iguais ao realizado.")
    elif clube["simulacao_final"] is not None:
        simulacao = Markup("Mantendo o aproveitamento de {}, terminaria com {} ({}º)").format(
            f"{clube['aproveitamento'] * 100:.0f}%", _b(f"{clube['simulacao_final']:.1f} pontos".replace(".", ",")),
            clube["posicao_simulada"])
        if tem_projecao:
            dif = round(clube["simulacao_final"] - clube["projecao_final"], 1)
            if abs(dif) < 1:
                conclusao = Markup("No ritmo atual, termina praticamente na projeção.")
            else:
                conclusao = Markup("No ritmo atual, terminaria {} {} da projeção.").format(
                    _b(f"{abs(dif):.1f} pontos".replace(".", ",")), "acima" if dif > 0 else "abaixo")
            adicionar("Projeção x simulação", Markup("{}; pela tierlist, a projeção é de {} ({}º). {}").format(
                simulacao, _b(_pts(clube["projecao_final"])), clube["posicao_projetada"], conclusao))
        else:
            adicionar("Projeção x simulação", simulacao + ".")

    return leituras
