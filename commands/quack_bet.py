import asyncio
import sqlite3

import discord
from discord.ext import commands
from discord import app_commands
from src.utils.bancos import TEMPORADA_TIERLIST
from src.utils.clubes_br import titulo_confronto
from src.utils.datas import formatar_data
from src.utils.links_site import link_site
from src.utils.rodadas_br import texto_com_rodada
from src.utils.triples_colors import get_sort_triples_color

from src.quack_bet import quack_banco
from src.quack_tierlist import ranking
from src.quack_tierlist.projecao import TOTAL_CLUBES
from src.quack_tierlist.ranking_consulta import get_ranking_tierlist

# Limite do Discord para a descrição de um embed.
LIMITE_DESCRICAO = 4096
MEDALHAS_POR_POSICAO = {1: "👑", 2: "🥈", 3: "🥉"}


def nome_membro(guild, user_id):
    """Nome de quem está no servidor, sem chamar a API do Discord (mesma regra do site)."""
    try:
        membro = guild.get_member(int(user_id)) if guild else None
    except (TypeError, ValueError):
        membro = None
    return membro.display_name if membro else "Usuário desconhecido"


def _nome_ciclo(ciclo):
    if ciclo["rodada_referencia"]:
        return f"da rodada {ciclo['rodada_referencia']}"
    return f"da votação de {formatar_data(ciclo['fechada_em'])}"


def _texto_destaque(titulo, destaque, detalhe, nomes):
    pessoas = [discord.utils.escape_markdown(nomes[user_id]) for user_id in destaque["user_ids"]]
    if not pessoas:
        return f"{titulo}: ninguém"

    lista = " e ".join(filter(None, [", ".join(pessoas[:-1]), pessoas[-1]]))
    empate = ", empatados" if len(pessoas) > 1 else ""
    return f"{titulo}: **{lista}** ({destaque['acertos']} de {destaque['maximo']} {detalhe}{empate})"


def _notas_tierlist(resultado, nomes):
    """Texto abaixo da lista: avisos, destaques e link."""
    notas = [
        f"⚠️ O ciclo {_nome_ciclo(ciclo)} é parcial: já entra no total e muda a cada jogo."
        for ciclo in resultado["ciclos"] if ciclo["situacao"] == ranking.PARCIAL
    ]

    faltam = resultado["jogos_sem_placar"]
    if faltam:
        texto = "Falta 1 placar" if faltam == 1 else f"Faltam {faltam} placares"
        notas.append(f"⏳ {texto} para encerrar o ranking.")

    destaques = resultado["destaques"]
    if destaques:
        notas.append(_texto_destaque("🏆 Maior soma", destaques["maior_soma"], "acertos", nomes))
        notas.append(_texto_destaque(
            "🔮 Melhor previsão inicial", destaques["melhor_previsao"], "no início x fim", nomes
        ))

    link = link_site("/?tipo=tierlist")
    if link:
        notas.append(f"[Ver cada ciclo no site]({link})")

    return "\n".join(notas)


def _blocos_ranking(linhas):
    """Top 3, 4º ao 10º e o restante, sem os blocos vazios."""
    blocos = (linhas[:3], linhas[3:10], linhas[10:])
    return "".join(f"```diff\n{''.join(bloco)}```" for bloco in blocos if bloco)


def _descricao_tierlist(resultado, nomes):
    """Lista e notas; a lista é cortada com "e mais N" para caber no embed."""
    linhas = []
    for pessoa in resultado["ranking"]:
        posicao = pessoa["posicao"]
        placar = f"{pessoa['total']}/{resultado['maximo']}"
        linhas.append(
            f"{posicao:>2}º {nomes[pessoa['user_id']]:<19} "
            f"{placar:<6} Acertos {MEDALHAS_POR_POSICAO.get(posicao, '')}\n"
        )

    notas = _notas_tierlist(resultado, nomes)

    def montar(quantidade):
        omitidas = len(linhas) - quantidade
        partes = [_blocos_ranking(linhas[:quantidade]), f"e mais {omitidas}" if omitidas else "", notas]
        return "\n".join(parte for parte in partes if parte)

    quantidade = len(linhas)
    while quantidade and len(montar(quantidade)) > LIMITE_DESCRICAO:
        quantidade -= 1
    return montar(quantidade)


def resposta_ranking_tierlist(resultado, guild):
    """Argumentos do followup.send da opção Tierlist: o embed ou um aviso."""
    if resultado["estado"] == ranking.SEM_VOTACAO:
        return {"content": (
            "🦆 O ranking da Tierlist ainda não começou: "
            f"não há votação fechada em {TEMPORADA_TIERLIST}."
        )}
    if resultado["estado"] == ranking.AGUARDANDO_TIMES:
        return {"content": (
            f"🦆 O ranking da Tierlist ainda não começou: ele aparece quando os {TOTAL_CLUBES} times tiverem jogado."
            " Os votos já fechados estão guardados."
        )}

    nomes = {p["user_id"]: nome_membro(guild, p["user_id"]) for p in resultado["ranking"]}
    resultado = ranking.ordenar_por_nome(resultado, nomes)

    titulo = "Quack Bet • Ranking da Tierlist 🦆"
    embed = discord.Embed(
        title=titulo,
        description=_descricao_tierlist(resultado, nomes),
        color=get_sort_triples_color()
    )
    embed.set_footer(text=titulo)
    return {"embed": embed}


class QuackBet(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

        quack_banco.setup_quack_bet_database()

        super().__init__()

    @app_commands.command(description='Mostra proximos jogos')
    async def proximos_jogos(self, interaction: discord.Integration):
        await interaction.response.defer()

        embed = discord.Embed(
            title="Quack Bet • Próximos Jogos <:brasileirao:1417954810803523795>",
            color=get_sort_triples_color()
        )

        lista_jogos = quack_banco.get_proximos_jogos()


        if not lista_jogos:
            embed.add_field(
                name=f"Sem jogos agendados",
                value=f"",
                inline=False
            )

        for jogo in lista_jogos:
            temporada = quack_banco.temporada_do_jogo(jogo['partida_data'])

            embed.add_field(
                name=titulo_confronto(jogo['clube_casa_id'], jogo['clube_visitante_id'], temporada),
                value=texto_com_rodada(
                    jogo['rodada'], formatar_data(jogo['partida_data'], jogo['horario_confirmado'])
                ),
                inline=False
            )

        await interaction.followup.send(embed=embed)


    @app_commands.command(description='Mostra o ranking do Quack Bet')
    @app_commands.describe(tipo="Escolha se o ranking será por pontos, por acertos ou da Tierlist")
    @app_commands.choices(tipo=[
        app_commands.Choice(name="Acertos", value="acertos"),
        app_commands.Choice(name="Pontos", value="pontos"),
        app_commands.Choice(name="Tierlist", value="tierlist")
    ])
    async def ranking_quack_bet(self, interaction: discord.Interaction, tipo: app_commands.Choice[str]):
        await interaction.response.defer()

        if tipo.value == "tierlist":
            await self._enviar_ranking_tierlist(interaction)
            return

        usuarios_db = quack_banco.get_ranking(tipo.value)

        if not usuarios_db:
            await interaction.followup.send("🦆 Ainda não há patos no lago.")
            return

        medalhas = ["👑", "🥈", "🥉", "", ""]
        top_ranking_numero = 3

        top_ranking = ""
        restante_top10 = ""
        restante = ""

        for idx, (user_id, valor) in enumerate(usuarios_db, start=1):
            user = await self.bot.fetch_user(int(user_id))
            nome = user.display_name

            medalha = medalhas[idx - 1] if idx <= top_ranking_numero else ""

            rotulo = "Pontos" if tipo.value == "pontos" else "Acertos"

            linha = (
                f"{idx:>2}º {nome:<20}"
                f"{round(valor):<6} {rotulo} {medalha}\n"
            )

            if idx <= top_ranking_numero:
                top_ranking += linha
            elif idx <= 10:
                restante_top10 += linha
            else:
                restante += linha

        descricao = (
            "```diff\n"
            f"{top_ranking}"
            "```"
            "```diff\n"
            f"{restante_top10}"
            "```"
            "```diff\n"
            f"{restante}"
            "```"
        )

        titulo = "Quack Bet • Ranking por Pontos 🦆" if tipo.value == "pontos" else "Quack Bet • Ranking por Acertos 🦆"

        embed = discord.Embed(
            title=titulo,
            description=descricao,
            color=get_sort_triples_color()
        )

        embed.set_footer(text=titulo)

        await interaction.followup.send(embed=embed)

    async def _enviar_ranking_tierlist(self, interaction):
        try:
            resultado = await asyncio.to_thread(get_ranking_tierlist, TEMPORADA_TIERLIST)
        except sqlite3.Error as erro:
            print(f"[ranking_quack_bet] ERRO ao ler o ranking da Tierlist: {erro}")
            await interaction.followup.send("❌ Não consegui ler o ranking da Tierlist. Tente de novo em instantes.")
            return

        guild = self.bot.guilds[0] if self.bot.guilds else None
        await interaction.followup.send(**resposta_ranking_tierlist(resultado, guild))


async def setup(bot):
    await bot.add_cog(QuackBet(bot))