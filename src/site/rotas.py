import asyncio
import sqlite3
from collections.abc import Awaitable, Callable
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp_jinja2
import jinja2
from aiohttp import web

from src.quack_bet import quack_banco
from src.quack_tierlist.marcas import PRIMEIRA_TEMPORADA_VOTOS
from src.quack_tierlist.projecao import TAMANHOS_TIERS, TOTAL_CLUBES
from src.quack_tierlist.ranking import ERRO_MAXIMO, ordenar_por_nome
from src.quack_tierlist.ranking_consulta import get_ranking_tierlist
from src.site import consultas, consultas_copa, consultas_projecao
from src.site.protecao import Cache, criar_limitador
from src.utils import bancos
from src.utils.datas import formatar_data

TEMPLATES_PATH = Path(__file__).parent / "templates"
TOP_EVOLUCAO = 10
TIPO_TIERLIST = "tierlist"

ROTULOS_PALPITE = {"1": "Casa", "E": "Empate", "2": "Visitante"}

# Temporadas do Brasileirão no site. A primeira é a padrão (URLs sem prefixo); as
# outras usam /{ano}. Trocar a ordem a cada temporada. Anos fora daqui dão 404 antes
# de qualquer nome de banco ser montado.
TEMPORADAS_BRASILEIRAO = (2027, 2026)
TEMPORADA_PADRAO = TEMPORADAS_BRASILEIRAO[0]
TEMPORADA_ANTERIOR = TEMPORADAS_BRASILEIRAO[1]

# Texto do menu de competições (header). Fixo: atualizar à mão quando a situação mudar.
COMPETICOES = {
    ("brasileirao", 2027): {
        "nome": "Brasileirão 27", "situacao": "Temporada atual", "atual": True, "encerrado": False,
    },
    ("brasileirao", 2026): {
        "nome": "Brasileirão 26", "situacao": "Encerrado", "atual": False, "encerrado": True,
    },
    ("copa", bancos.TEMPORADA_COPA): {
        "nome": "Copa do Mundo 26", "situacao": "Encerrada", "atual": False, "encerrado": False,
    },
}

# Seção do Brasileirão de cada página (páginas de detalhe contam como a lista delas).
SECOES_BRASILEIRAO = {"ranking": "", "jogos": "/jogos", "projecao": "/projecao"}


def avisar_temporadas_divergentes():
    """Avisa no log temporadas que ficaram para trás na virada. Só imprime."""
    temporadas = {
        "TEMPORADA_QUACK_BET": bancos.TEMPORADA_QUACK_BET,
        "TEMPORADA_TIERLIST": bancos.TEMPORADA_TIERLIST,
        "TEMPORADA_PADRAO": TEMPORADA_PADRAO,
    }
    if len(set(temporadas.values())) > 1:
        valores = ", ".join(f"{nome}={ano}" for nome, ano in temporadas.items())
        print(f"[temporadas] AVISO: as temporadas ativas não combinam ({valores}).")

    for ano in sorted({*temporadas.values(), *TEMPORADAS_BRASILEIRAO}):
        if ("brasileirao", ano) not in COMPETICOES:
            print(f"[temporadas] AVISO: falta o Brasileirão {ano} em COMPETICOES (src/site/rotas.py).")


def formatar_dia(valor):
    try:
        return datetime.strptime(valor, "%Y-%m-%d").strftime("%d/%m")
    except (TypeError, ValueError):
        return valor


def formatar_numero(valor, casas=2):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_porcentagem(valor, casas=0):
    return f"{valor * 100:.{casas}f}%".replace(".", ",")


def faixa_acerto(acertos, maximo):
    """Faixa de cor do Ranking da Tierlist: "baixo" (< 50%), "medio" (< 75%) ou "alto"."""
    if acertos * 2 < maximo:
        return "baixo"
    return "medio" if acertos * 4 < maximo * 3 else "alto"


def prefixo_brasileirao(temporada):
    return "" if temporada == TEMPORADA_PADRAO else f"/{temporada}"


def contexto_brasileirao(temporada):
    return {"campeonato": "brasileirao", "temporada": temporada, "prefixo": prefixo_brasileirao(temporada)}


def montar_menu_competicoes(campeonato, temporada, pagina):
    """Menu de competições do header: item atual e itens agrupados com o destino de cada um.

    Entre temporadas do Brasileirão mantém a seção (detalhe → lista); de e para a
    Copa vai ao Ranking.
    """
    na_copa = campeonato == "copa"
    secao = "" if na_copa else SECOES_BRASILEIRAO.get(pagina, "")

    def item(chave, href):
        dados = COMPETICOES[chave]
        return {**dados, "href": href, "selecionado": chave == (campeonato, temporada)}

    brasileirao = [
        item(("brasileirao", ano), (prefixo_brasileirao(ano) + secao) or "/")
        for ano in TEMPORADAS_BRASILEIRAO
    ]
    grupos = [
        {"titulo": "Brasileirão", "itens": brasileirao},
        {"titulo": "Copa do Mundo", "itens": [item(("copa", bancos.TEMPORADA_COPA), "/copa")]},
    ]
    itens = [i for grupo in grupos for i in grupo["itens"]]
    return {"atual": next(i for i in itens if i["selecionado"]), "grupos": grupos}


def get_temporada(request):
    """Temporada da URL (padrão sem prefixo), ou None se não for uma temporada do site."""
    bruto = request.match_info.get("temporada")
    if bruto is None:
        return TEMPORADA_PADRAO

    temporada = int(bruto)
    return temporada if temporada in TEMPORADAS_BRASILEIRAO else None


def _com_temporada(resposta_404: Callable[[web.Request], web.StreamResponse]):
    """Decorador: valida a temporada da URL e a entrega ao handler.

    Ano desconhecido → `resposta_404(request)`, antes de qualquer consulta.
    """
    def decorador(handler) -> Callable[[web.Request], Awaitable[web.StreamResponse]]:
        async def envolvido(request: web.Request) -> web.StreamResponse:
            temporada = get_temporada(request)
            if temporada is None:
                return resposta_404(request)
            return await handler(request, temporada)

        envolvido.__name__ = handler.__name__
        return envolvido
    return decorador


pagina_brasileirao = _com_temporada(lambda request: nao_encontrado(request, "Página não encontrada."))
api_brasileirao = _com_temporada(
    lambda request: web.json_response({"erro": "Temporada não encontrada."}, status=404)
)


def criar_app(bot):
    # O limitador vem primeiro, para que endereços inexistentes também contem no limite.
    app = web.Application(middlewares=[criar_limitador(limite_excedido), tratar_rota_inexistente])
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
    env.globals["menu_competicoes"] = montar_menu_competicoes
    env.globals["vagas_tiers"] = "-".join(map(str, TAMANHOS_TIERS))
    env.globals["primeira_temporada_tierlist"] = PRIMEIRA_TEMPORADA_VOTOS
    env.globals["faixa_acerto"] = faixa_acerto

    # Brasileirão: a temporada padrão não tem prefixo e as outras usam /{ano}
    # (páginas) e /api/{ano} (API). O ano é validado por get_temporada.
    for prefixo, prefixo_api in (("", "/api"), ("/{temporada:\\d{4}}", "/api/{temporada:\\d{4}}")):
        app.add_routes([
            web.get(prefixo or "/", pagina_ranking),
            web.get(f"{prefixo}/jogador/{{user_id}}", pagina_jogador),
            web.get(f"{prefixo}/jogos", pagina_jogos),
            web.get(f"{prefixo}/jogo/{{partida_id}}", pagina_jogo),
            web.get(f"{prefixo}/projecao", pagina_projecao),
            # Antes de /projecao/{clube_id}, que também casaria com /projecao/votos.
            web.get(f"{prefixo}/projecao/votos", pagina_votos),
            web.get(f"{prefixo}/projecao/votos/{{votacao_id}}", pagina_votos),
            web.get(f"{prefixo}/projecao/votos/{{votacao_id}}/{{user_id}}", pagina_votos),
            web.get(f"{prefixo}/projecao/{{clube_id}}", pagina_projecao_clube),
            web.get(f"{prefixo_api}/ranking", api_ranking),
            web.get(f"{prefixo_api}/jogador/{{user_id}}", api_jogador),
            web.get(f"{prefixo_api}/jogos", api_jogos),
            web.get(f"{prefixo_api}/jogo/{{partida_id}}", api_jogo),
            web.get(f"{prefixo_api}/projecao", api_projecao),
            web.get(f"{prefixo_api}/projecao/{{clube_id}}", api_projecao_clube),
        ])

    app.add_routes([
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


def nao_encontrado(request, mensagem, contexto=None):
    """404 com o header e o "Voltar" do campeonato/temporada da página (padrão: Brasileirão atual)."""
    contexto = contexto or contexto_brasileirao(TEMPORADA_PADRAO)
    return pagina_erro(request, 404, "Não encontrado", mensagem, contexto)


def pagina_erro(request, status, titulo, mensagem, contexto):
    return aiohttp_jinja2.render_template(
        "erro.html", request, {"titulo": titulo, "mensagem": mensagem, **contexto}, status=status
    )


# ----------------------------------------------------------------------------------
# Erros fora dos handlers (endereço sem rota e limite de acessos): não há temporada
# validada, então a resposta é escolhida pelo caminho da URL.

def primeiro_trecho(request):
    return request.path.strip("/").split("/")[0]


def contexto_da_url(request):
    """Campeonato/temporada do header e do "Voltar", pelo começo do caminho."""
    trecho = primeiro_trecho(request)
    if trecho == "copa":
        return COPA

    # Compara como texto: o trecho vem da URL e pode não ser um número.
    temporada = next((ano for ano in TEMPORADAS_BRASILEIRAO if str(ano) == trecho), TEMPORADA_PADRAO)
    return contexto_brasileirao(temporada)


def resposta_erro(request, status, titulo, mensagem, mensagem_api):
    """JSON nos endereços da API e `erro.html` nas páginas."""
    if primeiro_trecho(request) == "api":
        return web.json_response({"erro": mensagem_api}, status=status)

    return pagina_erro(request, status, titulo, mensagem, contexto_da_url(request))


def limite_excedido(request):
    mensagem = "Muitos acessos. Tente de novo em instantes."
    return resposta_erro(request, 429, "Muitos acessos", mensagem, mensagem)


@web.middleware
async def tratar_rota_inexistente(request, handler):
    # O aiohttp passa o segundo argumento pelo nome `handler`.
    try:
        return await handler(request)
    except web.HTTPNotFound:
        return resposta_erro(
            request, 404, "Não encontrado", "Página não encontrada.", "Endereço não encontrado."
        )


# ----------------------------------------------------------------------------------
# Dados
#
# As consultas ao SQLite rodam em outra thread (asyncio.to_thread) para não travar
# o bot, e o resultado de cada página fica em cache (protecao.CACHE_SEGUNDOS).

def get_tipo_ranking(request, temporada):
    tipo = request.query.get("tipo")
    if tipo == TIPO_TIERLIST and temporada >= PRIMEIRA_TEMPORADA_VOTOS:
        return tipo
    return tipo if tipo in consultas.TIPOS_RANKING else "acertos"


async def tem_quack_bet(temporada):
    """False se o banco do Quack Bet da temporada não existe (ou está sem tabelas)."""
    return await asyncio.to_thread(consultas.existe_banco, temporada)


def ranking_sem_quack_bet(tipo):
    return {
        "tipo": tipo,
        "ranking": [],
        "total_jogos": 0,
        "grafico": {"dias": [], "series": []},
        "lideranca": None,
        "sem_quack_bet": True,
        "temporada_anterior": TEMPORADA_ANTERIOR,
    }


async def dados_ranking_tierlist(request, temporada):
    """Ranking da Tierlist com os nomes. Erro de leitura do banco é propagado e não fica no cache."""
    async def produzir():
        resultado = await asyncio.to_thread(get_ranking_tierlist, temporada)
        com_membros(request.app["bot"], resultado["ranking"])
        nomes = {p["user_id"]: p["membro"]["nome"] for p in resultado["ranking"]}
        return {"tipo": TIPO_TIERLIST, **ordenar_por_nome(resultado, nomes)}

    return await request.app["cache"].obter(("ranking", temporada, TIPO_TIERLIST), produzir)


async def dados_ranking(request, temporada, tipo):
    # A Tierlist não depende do banco do Quack Bet: vem antes da checagem dele.
    if tipo == TIPO_TIERLIST:
        return await dados_ranking_tierlist(request, temporada)

    # O estado vazio fica fora do cache: quando o banco aparecer, o site passa a mostrá-lo.
    if not await tem_quack_bet(temporada):
        return ranking_sem_quack_bet(tipo)

    async def produzir():
        bot = request.app["bot"]
        ranking, total_jogos = await asyncio.to_thread(consultas.get_ranking, temporada, tipo)
        ranking = com_membros(bot, ranking)

        top = [linha["user_id"] for linha in ranking[:TOP_EVOLUCAO]]
        evolucao = await asyncio.to_thread(consultas.get_evolucao, temporada, top, tipo)

        grafico = {
            "dias": [formatar_dia(dia) for dia in evolucao["dias"]],
            "series": [
                {"nome": linha["membro"]["nome"], "pontos": evolucao["series"][linha["user_id"]]}
                for linha in ranking[:TOP_EVOLUCAO]
            ],
        }

        hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        lideranca = await asyncio.to_thread(consultas.get_liderancas, temporada, tipo, hoje)
        if lideranca:
            lideranca = com_nomes_lideranca(bot, lideranca)

        return {
            "tipo": tipo,
            "ranking": ranking,
            "total_jogos": total_jogos,
            "grafico": grafico,
            "lideranca": lideranca,
        }

    return await request.app["cache"].obter(("ranking", temporada, tipo), produzir)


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


async def dados_clubes(request, temporada):
    return await request.app["cache"].obter(
        ("clubes", temporada), lambda: asyncio.to_thread(consultas.listar_clubes, temporada)
    )


def jogos_sem_quack_bet():
    return {
        "jogos": [],
        "resumo": {"total": 0, "com_resultado": 0, "em_andamento": 0, "arquivados": 0},
        "clubes": [],
        "status_nomes": consultas.STATUS_NOMES,
        "filtro_status": None,
        "filtro_clube": None,
        "sem_quack_bet": True,
        "temporada_anterior": TEMPORADA_ANTERIOR,
    }


async def dados_jogos(request, temporada):
    if not await tem_quack_bet(temporada):
        return jogos_sem_quack_bet()

    status = parse_int(request.query.get("status"))
    if status not in consultas.STATUS_NOMES:
        status = None

    clubes = await dados_clubes(request, temporada)

    # Só aceita clubes que existem, para que valores aleatórios não gerem
    # consultas e entradas de cache novas.
    clube = request.query.get("clube") or None
    if clube not in {c["id"] for c in clubes}:
        clube = None

    jogos = await request.app["cache"].obter(
        ("jogos", temporada, status, clube),
        lambda: asyncio.to_thread(consultas.listar_jogos, temporada, status, clube),
    )

    resumo = await request.app["cache"].obter(
        ("resumo_jogos", temporada),
        lambda: asyncio.to_thread(consultas.get_resumo_resultados, temporada),
    )

    return {
        "jogos": jogos,
        "resumo": resumo,
        "clubes": clubes,
        "status_nomes": consultas.STATUS_NOMES,
        "filtro_status": status,
        "filtro_clube": clube,
    }


async def dados_jogo(request, temporada):
    partida_id = parse_int(request.match_info["partida_id"])
    if partida_id is None or not await tem_quack_bet(temporada):
        return None

    # As reações do Discord só valem para o banco que o bot está usando.
    banco_do_bot = temporada == bancos.TEMPORADA_QUACK_BET

    async def produzir():
        jogo = await asyncio.to_thread(consultas.get_jogo, temporada, partida_id)
        if not jogo:
            return None

        message_id = jogo.pop("message_id")
        jogo["palpites_abertos"] = banco_do_bot and jogo["status"] in (0, 1) and bool(message_id)
        jogo["erro_leitura"] = False

        if jogo["palpites_abertos"]:
            await preencher_palpites_abertos(request.app["bot"], jogo, message_id)

        com_membros(request.app["bot"], jogo["lista_palpites"])
        return jogo

    return await request.app["cache"].obter(("jogo", temporada, partida_id), produzir)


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


async def dados_jogador(request, temporada):
    user_id = request.match_info["user_id"]
    if not user_id.isdigit() or not await tem_quack_bet(temporada):
        return None

    async def produzir():
        jogador = await asyncio.to_thread(consultas.get_jogador, temporada, user_id)
        if jogador:
            jogador["membro"] = get_membro(request.app["bot"], user_id)
        return jogador

    return await request.app["cache"].obter(("jogador", temporada, user_id), produzir)


async def dados_projecao(request, temporada):
    async def produzir():
        dados = await asyncio.to_thread(consultas_projecao.get_projecao, temporada)
        if not dados:
            return None

        prefixo = prefixo_brasileirao(temporada)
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
                clube_id: consultas_projecao.gerar_leituras(c, dados["nomes_tiers"], acerto_medio, prefixo)
                for clube_id, c in clubes.items()
            },
        }

    return await request.app["cache"].obter(("projecao", temporada), produzir)


def achar_time(tierlist, clube_id):
    """Time do card da tierlist, ou None (sem tierlist fechada ou fora dela)."""
    faixas = tierlist["tiers"] if tierlist else []
    return next((t for faixa in faixas for t in faixa["clubes"] if t["id"] == clube_id), None)


def montar_resumo_tierlist(tierlist, clube_id):
    """Resumo do time na tierlist, para a página dele e a API (sem quem votou)."""
    time = achar_time(tierlist, clube_id)
    if not time:
        return None

    return {
        **{campo: time[campo] for campo in ("media", "posicao", "tier", "tier_tabela", "situacao")},
        "rodada_referencia": tierlist["rodada_referencia"],
        "votantes": tierlist["votantes"],
    }


async def dados_projecao_clube(request, temporada):
    """(dados gerais, clube) ou (dados, None) se o clube não existe."""
    dados = await dados_projecao(request, temporada)
    clube_id = request.match_info["clube_id"]

    if not dados or clube_id not in dados["clubes"]:
        return dados, None

    return dados, {
        **dados["clubes"][clube_id],
        "grafico": dados["graficos"][clube_id],
        "leituras": dados["leituras"][clube_id],
        "resumo_tierlist": montar_resumo_tierlist(dados["tierlist"], clube_id),
    }


async def dados_votos(request, temporada, votacao_id):
    """Ranking de uma votação fechada, com os nomes. None se a votação não existe."""
    async def produzir():
        votos = await asyncio.to_thread(consultas_projecao.get_votos, temporada, votacao_id)
        if not votos:
            return None

        com_membros(request.app["bot"], votos["pessoas"])
        return {**votos, "pessoas": consultas_projecao.ordenar_ranking(votos["pessoas"])}

    return await request.app["cache"].obter(("votos", temporada, votacao_id), produzir)


def achar_pessoa(votos, user_id):
    return next((p for p in votos["pessoas"] if p["user_id"] == user_id), None)


async def contexto_modal_time(request, temporada, tierlist):
    """O que o modal de um time usa além da tierlist. Vai só para o template, nunca para a API.

    "pessoas_votacao" fica None quando não há lista (sem tierlist ou temporada sem votos por
    pessoa) e também quando a leitura falha; nesse caso o modal mostra um aviso.
    """
    mostrar_pessoas = temporada >= PRIMEIRA_TEMPORADA_VOTOS
    pessoas = None

    if tierlist and mostrar_pessoas:
        votacao_id = tierlist["votacao_id"]
        try:
            votos = await dados_votos(request, temporada, votacao_id)
        except sqlite3.Error as error:
            print(f"Site: erro ao ler quem votou na votação {votacao_id} de {temporada}: {error}")
        else:
            if votos:
                pessoas = consultas_projecao.agrupar_pessoas(votos["pessoas"])
            else:
                print(f"Site: sem dados de quem votou na votação {votacao_id} de {temporada}.")

    return {"mostrar_pessoas": mostrar_pessoas, "pessoas_votacao": pessoas, "total_clubes": TOTAL_CLUBES}


async def links_votacoes(request, temporada, votacoes, user_id):
    """Seletor de votação: mantém a pessoa nas votações em que ela votou."""
    links = []
    for votacao in votacoes:
        href = f"{prefixo_brasileirao(temporada)}/projecao/votos/{votacao['votacao_id']}"
        if user_id:
            votos = await dados_votos(request, temporada, votacao["votacao_id"])
            if votos and achar_pessoa(votos, user_id):
                href += f"/{user_id}"
        links.append({**votacao, "href": href})
    return links


# ----------------------------------------------------------------------------------
# Páginas
# Os dados vêm do cache: as páginas criam um contexto novo em vez de alterá-los.

@pagina_brasileirao
async def pagina_ranking(request, temporada):
    dados = await dados_ranking(request, temporada, get_tipo_ranking(request, temporada))
    contexto = {**dados, **contexto_brasileirao(temporada), "pagina": "ranking"}

    if dados["tipo"] != TIPO_TIERLIST:
        return aiohttp_jinja2.render_template("ranking.html", request, contexto)

    return aiohttp_jinja2.render_template(
        "ranking_tierlist.html", request,
        {**contexto, "total_clubes": TOTAL_CLUBES, "erro_maximo": ERRO_MAXIMO},
    )


@pagina_brasileirao
async def pagina_jogos(request, temporada):
    dados = await dados_jogos(request, temporada)
    return aiohttp_jinja2.render_template(
        "jogos.html", request, {**dados, **contexto_brasileirao(temporada), "pagina": "jogos"}
    )


@pagina_brasileirao
async def pagina_jogo(request, temporada):
    jogo = await dados_jogo(request, temporada)
    contexto = contexto_brasileirao(temporada)

    if not jogo:
        return nao_encontrado(request, "Jogo não encontrado.", contexto)

    return aiohttp_jinja2.render_template(
        "jogo.html", request, {"jogo": jogo, **contexto, "pagina": "jogos"}
    )


@pagina_brasileirao
async def pagina_jogador(request, temporada):
    jogador = await dados_jogador(request, temporada)
    contexto = contexto_brasileirao(temporada)

    if not jogador:
        return nao_encontrado(request, "Jogador não encontrado.", contexto)

    return aiohttp_jinja2.render_template(
        "jogador.html", request, {"jogador": jogador, **contexto, "pagina": "ranking"}
    )


@pagina_brasileirao
async def pagina_projecao(request, temporada):
    dados = await dados_projecao(request, temporada)
    modal = await contexto_modal_time(request, temporada, dados["tierlist"] if dados else None)
    return aiohttp_jinja2.render_template(
        "projecao.html", request,
        {
            "dados": dados,
            **modal,
            "tem_votos": temporada >= PRIMEIRA_TEMPORADA_VOTOS,
            **contexto_brasileirao(temporada),
            "pagina": "projecao",
        },
    )


@pagina_brasileirao
async def pagina_votos(request, temporada):
    contexto = contexto_brasileirao(temporada)
    if temporada < PRIMEIRA_TEMPORADA_VOTOS:
        return nao_encontrado(request, "Página não encontrada.", contexto)

    # A lista fica fora do cache: o link de uma votação recém-fechada vale na hora.
    votacoes = await asyncio.to_thread(consultas_projecao.get_votacoes_fechadas, temporada)
    pedida = request.match_info.get("votacao_id")
    user_id = request.match_info.get("user_id")

    # Sem votação na URL, abre a última fechada. O ID da URL é comparado como texto
    # e só vai ao banco se estiver na lista.
    votacao = next((v for v in votacoes if pedida in (None, str(v["votacao_id"]))), None)
    votos = await dados_votos(request, temporada, votacao["votacao_id"]) if votacao else None

    if pedida is not None and not votos:
        return nao_encontrado(request, "Votação não encontrada ou ainda aberta.", contexto)

    pessoa = None
    if user_id is not None:
        pessoa = achar_pessoa(votos, user_id)
        if not pessoa:
            return nao_encontrado(request, "Essa pessoa não votou nesta votação.", contexto)

    return aiohttp_jinja2.render_template(
        "votos.html", request,
        {
            "votacao": votacao,
            "votacoes": await links_votacoes(request, temporada, votacoes, user_id),
            "votos": votos,
            "pessoa": pessoa,
            "tiers": consultas_projecao.montar_tierlist_pessoa(pessoa, temporada) if pessoa else None,
            "total_clubes": TOTAL_CLUBES,
            **contexto,
            "pagina": "projecao",
        },
    )


@pagina_brasileirao
async def pagina_projecao_clube(request, temporada):
    dados, clube = await dados_projecao_clube(request, temporada)
    contexto = contexto_brasileirao(temporada)

    if not clube:
        return nao_encontrado(request, "Time não encontrado.", contexto)

    opcoes = sorted((c["clube"] for c in dados["tabela"]), key=lambda c: c["nome"])
    modal = await contexto_modal_time(request, temporada, dados["tierlist"])
    return aiohttp_jinja2.render_template(
        "projecao_clube.html", request,
        {
            "dados": dados,
            "clube": clube,
            "time_tierlist": achar_time(dados["tierlist"], clube["clube"]["id"]),
            "opcoes": opcoes,
            **modal,
            **contexto,
            "pagina": "projecao",
        },
    )


# ----------------------------------------------------------------------------------
# API (JSON)

@api_brasileirao
async def api_ranking(request, temporada):
    tipo = get_tipo_ranking(request, temporada)
    return web.json_response(await dados_ranking(request, temporada, tipo))


@api_brasileirao
async def api_jogos(request, temporada):
    dados = await dados_jogos(request, temporada)
    return web.json_response({"jogos": dados["jogos"], "resumo": dados["resumo"]})


@api_brasileirao
async def api_jogo(request, temporada):
    jogo = await dados_jogo(request, temporada)

    if not jogo:
        return web.json_response({"erro": "Jogo não encontrado."}, status=404)

    return web.json_response(jogo)


@api_brasileirao
async def api_jogador(request, temporada):
    jogador = await dados_jogador(request, temporada)

    if not jogador:
        return web.json_response({"erro": "Jogador não encontrado."}, status=404)

    return web.json_response(jogador)


@api_brasileirao
async def api_projecao(request, temporada):
    dados = await dados_projecao(request, temporada)

    if not dados:
        return web.json_response({"erro": "Ainda não há jogos sincronizados."}, status=404)

    return web.json_response({k: v for k, v in dados.items() if k not in ("clubes", "graficos", "leituras")})


@api_brasileirao
async def api_projecao_clube(request, temporada):
    _, clube = await dados_projecao_clube(request, temporada)

    if not clube:
        return web.json_response({"erro": "Time não encontrado."}, status=404)

    return web.json_response(clube)


# ----------------------------------------------------------------------------------
# Copa do Mundo
# Mesmas proteções do Brasileirão: consultas em outra thread, cache por página e
# filtros validados. As chaves de cache começam com "copa".

COPA = {"campeonato": "copa", "temporada": bancos.TEMPORADA_COPA, "prefixo": "/copa"}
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
        return nao_encontrado(request, "Jogo não encontrado.", COPA)

    return aiohttp_jinja2.render_template(
        "jogo.html", request, {"jogo": jogo, **COPA, "pagina": "jogos"}
    )


async def pagina_copa_jogador(request):
    jogador = await dados_copa_jogador(request)

    if not jogador:
        return nao_encontrado(request, "Jogador não encontrado.", COPA)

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
