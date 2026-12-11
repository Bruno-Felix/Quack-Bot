import asyncio
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp_jinja2
import jinja2
from aiohttp import web

from src.quack_bet import quack_banco
from src.site import consultas, consultas_copa, consultas_projecao
from src.site.protecao import Cache, criar_limitador

TEMPLATES_PATH = Path(__file__).parent / "templates"
TOP_EVOLUCAO = 10

ROTULOS_PALPITE = {"1": "Casa", "E": "Empate", "2": "Visitante"}


def formatar_data(valor):
    try:
        return datetime.strptime(valor, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return valor or "-"


def formatar_dia(valor):
    try:
        return datetime.strptime(valor, "%Y-%m-%d").strftime("%d/%m")
    except (TypeError, ValueError):
        return valor


def formatar_numero(valor, casas=2):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_porcentagem(valor, casas=0):
    return f"{valor * 100:.{casas}f}%".replace(".", ",")


def criar_app(bot):
    app = web.Application(middlewares=[criar_limitador()])
    app["bot"] = bot
    app["cache"] = Cache()

    env = aiohttp_jinja2.setup(
        app,
        loader=jinja2.FileSystemLoader(TEMPLATES_PATH),
        autoescape=jinja2.select_autoescape(["html"]),
    )
    env.filters["data"] = formatar_data
    env.filters["numero"] = formatar_numero
    env.filters["dia"] = formatar_dia
    env.filters["porcentagem"] = formatar_porcentagem
    env.globals["rotulos"] = ROTULOS_PALPITE

    app.add_routes([
        web.get("/", pagina_ranking),
        web.get("/jogador/{user_id}", pagina_jogador),
        web.get("/jogos", pagina_jogos),
        web.get("/jogo/{partida_id}", pagina_jogo),
        web.get("/api/ranking", api_ranking),
        web.get("/api/jogador/{user_id}", api_jogador),
        web.get("/api/jogos", api_jogos),
        web.get("/api/jogo/{partida_id}", api_jogo),
        web.get("/projecao", pagina_projecao),
        web.get("/projecao/{clube_id}", pagina_projecao_clube),
        web.get("/api/projecao", api_projecao),
        web.get("/api/projecao/{clube_id}", api_projecao_clube),
        web.get("/copa", pagina_copa_ranking),
        web.get("/copa/jogos", pagina_copa_jogos),
        web.get("/copa/jogo/{partida_id}", pagina_copa_jogo),
        web.get("/copa/jogador/{user_id}", pagina_copa_jogador),
        web.get("/api/copa/ranking", api_copa_ranking),
        web.get("/api/copa/jogos", api_copa_jogos),
        web.get("/api/copa/jogo/{partida_id}", api_copa_jogo),
        web.get("/api/copa/jogador/{user_id}", api_copa_jogador),
    ])

    return app


# ----------------------------------------------------------------------------------
# Membros do Discord

def get_membro(bot, user_id):
    guild = bot.guilds[0] if bot.guilds else None
    membro = None

    try:
        membro = guild.get_member(int(user_id)) if guild else None
    except (TypeError, ValueError):
        pass

    if membro:
        return {"nome": membro.display_name, "avatar": membro.display_avatar.url}

    return {"nome": "Usuário desconhecido", "avatar": None}


def com_membros(bot, itens, campo="user_id"):
    for item in itens:
        item["membro"] = get_membro(bot, item[campo])
    return itens


def parse_int(valor):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def nao_encontrado(request, mensagem, campeonato="brasileirao"):
    return aiohttp_jinja2.render_template(
        "erro.html", request, {"mensagem": mensagem, "campeonato": campeonato}, status=404
    )


# ----------------------------------------------------------------------------------
# Dados
#
# As consultas ao SQLite rodam em outra thread (asyncio.to_thread) para não travar
# o bot, e o resultado de cada página fica em cache (protecao.CACHE_SEGUNDOS).

def get_tipo_ranking(request):
    tipo = request.query.get("tipo")
    return tipo if tipo in consultas.TIPOS_RANKING else "acertos"


async def dados_ranking(request, tipo):
    async def produzir():
        bot = request.app["bot"]
        ranking, total_jogos = await asyncio.to_thread(consultas.get_ranking, tipo)
        ranking = com_membros(bot, ranking)

        top = [linha["user_id"] for linha in ranking[:TOP_EVOLUCAO]]
        evolucao = await asyncio.to_thread(consultas.get_evolucao, top, tipo)

        grafico = {
            "dias": [formatar_dia(dia) for dia in evolucao["dias"]],
            "series": [
                {"nome": linha["membro"]["nome"], "pontos": evolucao["series"][linha["user_id"]]}
                for linha in ranking[:TOP_EVOLUCAO]
            ],
        }

        hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        lideranca = await asyncio.to_thread(consultas.get_liderancas, tipo, hoje)
        if lideranca:
            lideranca = com_nomes_lideranca(bot, lideranca)

        return {
            "tipo": tipo,
            "ranking": ranking,
            "total_jogos": total_jogos,
            "grafico": grafico,
            "lideranca": lideranca,
        }

    return await request.app["cache"].obter(("ranking", tipo), produzir)


def com_nomes_lideranca(bot, lideranca):
    """Acrescenta nomes/avatares e troca datas por texto (para o template e o JSON)."""
    com_membros(bot, lideranca["todos"])
    nomes = {j["user_id"]: j["membro"]["nome"] for j in lideranca["todos"]}

    def juntar(user_ids):
        return " e ".join(nomes.get(u, "Usuário desconhecido") for u in user_ids)

    for trecho in lideranca["trechos"]:
        trecho["nomes"] = juntar(trecho["user_ids"])
    lideranca["atual"]["nomes"] = juntar(lideranca["atual"]["user_ids"])
    lideranca["maior_periodo"]["nome"] = nomes.get(lideranca["maior_periodo"]["user_id"])

    return datas_em_texto(lideranca)


def datas_em_texto(valor):
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {k: datas_em_texto(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [datas_em_texto(v) for v in valor]
    return valor


async def dados_clubes(request):
    return await request.app["cache"].obter(
        ("clubes",), lambda: asyncio.to_thread(consultas.listar_clubes)
    )


async def dados_jogos(request):
    status = parse_int(request.query.get("status"))
    if status not in consultas.STATUS_NOMES:
        status = None

    clubes = await dados_clubes(request)

    # Só aceita clubes que existem, para que valores aleatórios não gerem
    # consultas e entradas de cache novas.
    clube = request.query.get("clube") or None
    if clube not in {c["id"] for c in clubes}:
        clube = None

    jogos = await request.app["cache"].obter(
        ("jogos", status, clube),
        lambda: asyncio.to_thread(consultas.listar_jogos, status, clube),
    )

    resumo = await request.app["cache"].obter(
        ("resumo_jogos",), lambda: asyncio.to_thread(consultas.get_resumo_resultados)
    )

    return {
        "jogos": jogos,
        "resumo": resumo,
        "clubes": clubes,
        "status_nomes": consultas.STATUS_NOMES,
        "filtro_status": status,
        "filtro_clube": clube,
    }


async def dados_jogo(request):
    partida_id = parse_int(request.match_info["partida_id"])
    if partida_id is None:
        return None

    async def produzir():
        jogo = await asyncio.to_thread(consultas.get_jogo, partida_id)
        if not jogo:
            return None

        message_id = jogo.pop("message_id")
        jogo["palpites_abertos"] = jogo["status"] in (0, 1) and bool(message_id)
        jogo["erro_leitura"] = False

        if jogo["palpites_abertos"]:
            await preencher_palpites_abertos(request.app["bot"], jogo, message_id)

        com_membros(request.app["bot"], jogo["lista_palpites"])
        return jogo

    return await request.app["cache"].obter(("jogo", partida_id), produzir)


async def preencher_palpites_abertos(bot, jogo, message_id):
    """Palpites de jogo ainda aberto: lidos das reações no Discord (não estão no banco).

    Fica no cache junto com a página, então são no máximo uma leitura por jogo
    a cada SITE_CACHE_SECONDS.
    """
    try:
        lidos = await quack_banco.ler_palpites_mensagem(bot, message_id)
    except Exception as error:
        print(f"Site: erro ao ler palpites do jogo {jogo['partida_id']} no Discord: {error}")
        jogo["erro_leitura"] = True
        return

    contagem = {"1": 0, "E": 0, "2": 0}
    for _, palpite in lidos:
        contagem[palpite] += 1

    jogo["palpites"] = contagem
    jogo["total_palpites"] = len(lidos)
    jogo["lista_palpites"] = [
        {"user_id": user_id, "palpite": palpite, "acertou": False}
        for user_id, palpite in sorted(lidos, key=lambda p: (p[1], p[0]))
    ]


async def dados_jogador(request):
    user_id = request.match_info["user_id"]
    if not user_id.isdigit():
        return None

    async def produzir():
        jogador = await asyncio.to_thread(consultas.get_jogador, user_id)
        if jogador:
            jogador["membro"] = get_membro(request.app["bot"], user_id)
        return jogador

    return await request.app["cache"].obter(("jogador", user_id), produzir)


async def dados_projecao(request):
    async def produzir():
        dados = await asyncio.to_thread(consultas_projecao.get_projecao)
        if not dados:
            return None

        clubes = dados["clubes"]
        acerto_medio = consultas_projecao.acerto_medio_regra(clubes)
        return {
            **dados,
            # Tabela sem a lista de jogos (vai na página de cada clube).
            "tabela": [
                {k: v for k, v in c.items() if k != "jogos"}
                for c in sorted(clubes.values(), key=lambda c: c["posicao"])
            ],
            "graficos": {
                clube_id: consultas_projecao.montar_grafico(c) for clube_id, c in clubes.items()
            },
            "leituras": {
                clube_id: consultas_projecao.gerar_leituras(c, dados["nomes_tiers"], acerto_medio)
                for clube_id, c in clubes.items()
            },
        }

    return await request.app["cache"].obter(("projecao",), produzir)


async def dados_projecao_clube(request):
    """(dados gerais, clube) ou (dados, None) se o clube não existe."""
    dados = await dados_projecao(request)
    clube_id = request.match_info["clube_id"]

    if not dados or clube_id not in dados["clubes"]:
        return dados, None

    return dados, {
        **dados["clubes"][clube_id],
        "grafico": dados["graficos"][clube_id],
        "leituras": dados["leituras"][clube_id],
    }


# ----------------------------------------------------------------------------------
# Páginas
# Os dados vêm do cache: as páginas criam um contexto novo em vez de alterá-los.

async def pagina_ranking(request):
    dados = await dados_ranking(request, get_tipo_ranking(request))
    return aiohttp_jinja2.render_template(
        "ranking.html", request, {**dados, "pagina": "ranking"}
    )


async def pagina_jogos(request):
    dados = await dados_jogos(request)
    return aiohttp_jinja2.render_template(
        "jogos.html", request, {**dados, "pagina": "jogos"}
    )


async def pagina_jogo(request):
    jogo = await dados_jogo(request)

    if not jogo:
        return nao_encontrado(request, "Jogo não encontrado.")

    return aiohttp_jinja2.render_template(
        "jogo.html", request, {"jogo": jogo, "pagina": "jogos"}
    )


async def pagina_jogador(request):
    jogador = await dados_jogador(request)

    if not jogador:
        return nao_encontrado(request, "Jogador não encontrado.")

    return aiohttp_jinja2.render_template(
        "jogador.html", request, {"jogador": jogador, "pagina": "ranking"}
    )


async def pagina_projecao(request):
    dados = await dados_projecao(request)
    return aiohttp_jinja2.render_template(
        "projecao.html", request, {"dados": dados, "pagina": "projecao"}
    )


async def pagina_projecao_clube(request):
    dados, clube = await dados_projecao_clube(request)

    if not clube:
        return nao_encontrado(request, "Time não encontrado.")

    opcoes = sorted((c["clube"] for c in dados["tabela"]), key=lambda c: c["nome"])
    return aiohttp_jinja2.render_template(
        "projecao_clube.html", request,
        {"dados": dados, "clube": clube, "opcoes": opcoes, "pagina": "projecao"},
    )


# ----------------------------------------------------------------------------------
# API (JSON)

async def api_ranking(request):
    return web.json_response(await dados_ranking(request, get_tipo_ranking(request)))


async def api_jogos(request):
    dados = await dados_jogos(request)
    return web.json_response({"jogos": dados["jogos"], "resumo": dados["resumo"]})


async def api_jogo(request):
    jogo = await dados_jogo(request)

    if not jogo:
        return web.json_response({"erro": "Jogo não encontrado."}, status=404)

    return web.json_response(jogo)


async def api_jogador(request):
    jogador = await dados_jogador(request)

    if not jogador:
        return web.json_response({"erro": "Jogador não encontrado."}, status=404)

    return web.json_response(jogador)


async def api_projecao(request):
    dados = await dados_projecao(request)

    if not dados:
        return web.json_response({"erro": "Ainda não há jogos sincronizados."}, status=404)

    return web.json_response({k: v for k, v in dados.items() if k not in ("clubes", "graficos", "leituras")})


async def api_projecao_clube(request):
    _, clube = await dados_projecao_clube(request)

    if not clube:
        return web.json_response({"erro": "Time não encontrado."}, status=404)

    return web.json_response(clube)


# ----------------------------------------------------------------------------------
# Copa do Mundo
# Mesmas proteções do Brasileirão: consultas em outra thread, cache por página e
# filtros validados. As chaves de cache começam com "copa".

COPA = {"campeonato": "copa", "prefixo": "/copa"}
ABAS_RANKING_COPA = ("palpites", "grupos")


async def dados_copa_ranking(request):
    async def produzir():
        bot = request.app["bot"]
        ranking, total_jogos = await asyncio.to_thread(consultas_copa.get_ranking)
        ranking = com_membros(bot, ranking)

        top = [linha["user_id"] for linha in ranking[:TOP_EVOLUCAO]]
        evolucao = await asyncio.to_thread(consultas_copa.get_evolucao, top)
        grafico = {
            "dias": [formatar_dia(dia) for dia in evolucao["dias"]],
            "series": [
                {"nome": linha["membro"]["nome"], "pontos": evolucao["series"][linha["user_id"]]}
                for linha in ranking[:TOP_EVOLUCAO]
            ],
        }

        aposta = await asyncio.to_thread(consultas_copa.get_ranking_aposta_grupos)
        if aposta:
            com_membros(bot, aposta["ranking"])

        return {
            "ranking": ranking,
            "total_jogos": total_jogos,
            "grafico": grafico,
            "aposta_grupos": aposta,
        }

    return await request.app["cache"].obter(("copa", "ranking"), produzir)


async def dados_copa_filtros(request):
    return await request.app["cache"].obter(
        ("copa", "filtros"), lambda: asyncio.to_thread(consultas_copa.listar_filtros)
    )


async def dados_copa_jogos(request):
    status = parse_int(request.query.get("status"))
    if status not in consultas.STATUS_NOMES_COPA:
        status = None

    filtros = await dados_copa_filtros(request)

    # Só aceita fases e seleções que existem nos jogos.
    fase = request.query.get("fase") or None
    if fase not in {f for f, _ in filtros["fases"]}:
        fase = None

    selecao = request.query.get("selecao") or None
    if selecao not in {s["id"] for s in filtros["selecoes"]}:
        selecao = None

    jogos = await request.app["cache"].obter(
        ("copa", "jogos", status, fase, selecao),
        lambda: asyncio.to_thread(consultas_copa.listar_jogos, status, fase, selecao),
    )

    return {
        "jogos": jogos,
        "fases": filtros["fases"],
        "selecoes": filtros["selecoes"],
        "status_nomes": consultas.STATUS_NOMES_COPA,
        "filtro_status": status,
        "filtro_fase": fase,
        "filtro_selecao": selecao,
    }


async def dados_copa_jogo(request):
    partida_id = parse_int(request.match_info["partida_id"])
    if partida_id is None:
        return None

    async def produzir():
        jogo = await asyncio.to_thread(consultas_copa.get_jogo, partida_id)
        if not jogo:
            return None

        message_id = jogo.pop("message_id")
        jogo["palpites_abertos"] = jogo["status"] in (0, 1) and bool(message_id)
        jogo["erro_leitura"] = False

        if jogo["palpites_abertos"]:
            await preencher_palpites_abertos(request.app["bot"], jogo, message_id)

        com_membros(request.app["bot"], jogo["lista_palpites"])
        return jogo

    return await request.app["cache"].obter(("copa", "jogo", partida_id), produzir)


async def dados_copa_jogador(request):
    user_id = request.match_info["user_id"]
    if not user_id.isdigit():
        return None

    async def produzir():
        jogador = await asyncio.to_thread(consultas_copa.get_jogador, user_id)
        if jogador:
            jogador["membro"] = get_membro(request.app["bot"], user_id)
        return jogador

    return await request.app["cache"].obter(("copa", "jogador", user_id), produzir)


async def pagina_copa_ranking(request):
    dados = await dados_copa_ranking(request)
    aba = request.query.get("aba")
    if aba not in ABAS_RANKING_COPA:
        aba = "palpites"

    return aiohttp_jinja2.render_template(
        "copa_ranking.html", request, {**dados, **COPA, "aba": aba, "pagina": "ranking"}
    )


async def pagina_copa_jogos(request):
    dados = await dados_copa_jogos(request)
    return aiohttp_jinja2.render_template(
        "copa_jogos.html", request, {**dados, **COPA, "pagina": "jogos"}
    )


async def pagina_copa_jogo(request):
    jogo = await dados_copa_jogo(request)

    if not jogo:
        return nao_encontrado(request, "Jogo não encontrado.", "copa")

    return aiohttp_jinja2.render_template(
        "jogo.html", request, {"jogo": jogo, **COPA, "pagina": "jogos"}
    )


async def pagina_copa_jogador(request):
    jogador = await dados_copa_jogador(request)

    if not jogador:
        return nao_encontrado(request, "Jogador não encontrado.", "copa")

    return aiohttp_jinja2.render_template(
        "jogador.html", request, {"jogador": jogador, **COPA, "pagina": "ranking"}
    )


async def api_copa_ranking(request):
    return web.json_response(await dados_copa_ranking(request))


async def api_copa_jogos(request):
    dados = await dados_copa_jogos(request)
    return web.json_response({"jogos": dados["jogos"]})


async def api_copa_jogo(request):
    jogo = await dados_copa_jogo(request)

    if not jogo:
        return web.json_response({"erro": "Jogo não encontrado."}, status=404)

    return web.json_response(jogo)


async def api_copa_jogador(request):
    jogador = await dados_copa_jogador(request)

    if not jogador:
        return web.json_response({"erro": "Jogador não encontrado."}, status=404)

    return web.json_response(jogador)
