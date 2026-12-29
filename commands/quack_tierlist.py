import asyncio
import os
import unicodedata
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from src.quack_bet import quack_banco
from src.quack_tierlist import marcas, tierlist_banco
from src.quack_tierlist.endpoints_espn import get_partidas_espn
from src.quack_tierlist.projecao import NOMES_TIERS, TAMANHOS_TIERS, TOTAL_CLUBES
from src.utils.bancos import TEMPORADA_TIERLIST
from src.utils.clubes_br import arquivo_times, clubes_sem_cadastro, get_clube
from src.utils.datas import formatar_data
from src.utils.triples_colors import get_sort_triples_color

QUACK_BOT_CHANNEL_ID = os.getenv('QUACK_BOT_CHANNEL_ID')
EMOJI_BRASILEIRAO = "<:brasileirao:1417954810803523795>"
TOTAL_JOGOS_TEMPORADA = tierlist_banco.RODADAS_TEMPORADA * tierlist_banco.JOGOS_POR_RODADA
AVISO_SEM_POSTAGEM = "✅ Voto registrado, mas não consegui postar no canal."


def nome_clube(clube_id, temporada=None):
    clube = get_clube(clube_id, temporada) or {}
    return clube.get("nome", f"Clube {clube_id}")


def texto_clube(clube_id, temporada=None):
    clube = get_clube(clube_id, temporada) or {}
    emoji = clube.get("emoji", "")
    return f"{emoji} {nome_clube(clube_id, temporada)}".strip()


def chave_nome_clube(clube_id, temporada):
    """Chave de ordem alfabética: nome do clube sem acentos nem maiúsculas."""
    decomposto = unicodedata.normalize("NFKD", nome_clube(clube_id, temporada))
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()


def embed_tierlist(titulo, clubes, descricao=None, temporada=None):
    """clubes: lista de {"clube_id", "tier", "media"} já ordenada por posição."""
    embed = discord.Embed(title=titulo, description=descricao, color=get_sort_triples_color())

    for tier in range(1, len(TAMANHOS_TIERS) + 1):
        linhas = []
        for c in clubes:
            if c["tier"] != tier:
                continue
            media = f" · média {c['media']:.2f}".replace(".", ",") if c.get("media") is not None else ""
            linhas.append(f"{texto_clube(c['clube_id'], temporada)}{media}")

        embed.add_field(
            name=f"Tier {tier} · {NOMES_TIERS[tier]}",
            value="\n".join(linhas) or "-",
            inline=False,
        )

    return embed


# ----------------------------------------------------------------------------------
# Tierlist de uma pessoa (votação fechada), com as marcas de acerto

def link_votos(temporada, votacao_id, user_id):
    """Link da pessoa na página Votos do site, ou None.

    Sem SITE_URL válida (http/https) não há link. O endereço sem prefixo é o da
    temporada ativa, então outra temporada também fica sem link.
    """
    base = (os.getenv("SITE_URL") or "").strip().rstrip("/")
    if temporada != TEMPORADA_TIERLIST or not base.lower().startswith(("http://", "https://")):
        return None
    return f"{base}/projecao/votos/{votacao_id}/{user_id}"


def nome_votacao(votacao):
    rodada = votacao["rodada_referencia"]
    return f"rodada {rodada}" if rodada else f"votação de {formatar_data(votacao['fechada_em'])}"


def texto_marca(marca):
    return f"{marcas.SIMBOLOS_MARCAS[marca]} {marcas.ROTULOS_MARCAS[marca]}"


def descricao_marcas(votacao, resultado, voto, link):
    """Placar, legenda e link do embed de uma pessoa."""
    fixa = resultado["marca_fixa"]
    total = len(voto["clubes"])

    placar = []
    if resultado["tem_verde"]:
        placar.append(f"{texto_marca(marcas.VERDE)}: **{voto['acertos_verdes']}/{total}**")
    placar.append(f"{texto_marca(fixa)}: **{voto['acertos_fixos']}/{total}**")

    explicacoes = {
        marcas.VERDE: "mesmo tier da tabela atual",
        marcas.AMARELO: "mesmo tier da tabela no fechamento da votação",
        marcas.AZUL: "mesmo tier da tierlist do servidor",
    }
    if not resultado["tem_verde"]:
        explicacoes[marcas.VERDE] += f" (aparece quando os {TOTAL_CLUBES} times tiverem jogado)"
    legenda = [f"{texto_marca(marca)} = {explicacoes[marca]}" for marca in (marcas.VERDE, fixa)]

    linhas = [
        f"Votação fechada em {formatar_data(votacao['fechada_em'])}.",
        " · ".join(placar),
        "",
        *legenda,
    ]
    if link:
        linhas += ["", f"[Ver no site]({link})"]
    return "\n".join(linhas)


def embed_marcas(pessoa, temporada, votacao, resultado, link):
    """Embed com o voto da pessoa por tier e as marcas escritas ao lado de cada time."""
    voto = resultado["pessoas"][str(pessoa.id)]
    embed = discord.Embed(
        title=f"Tierlist de {pessoa.display_name} · Brasileirão {temporada} · "
              f"{nome_votacao(votacao)} {EMOJI_BRASILEIRAO}",
        description=descricao_marcas(votacao, resultado, voto, link),
        color=get_sort_triples_color(),
    )

    ordenados = sorted(voto["clubes"], key=lambda c: chave_nome_clube(c, temporada))
    for tier in range(1, len(TAMANHOS_TIERS) + 1):
        linhas = []
        for clube_id in ordenados:
            clube = voto["clubes"][clube_id]
            if clube["tier"] != tier:
                continue
            acertos = []
            if clube["verde"]:
                acertos.append(texto_marca(marcas.VERDE))
            if clube["fixa"]:
                acertos.append(texto_marca(resultado["marca_fixa"]))
            linhas.append(" · ".join([texto_clube(clube_id, temporada), *acertos]))

        embed.add_field(
            name=f"Tier {tier} · {NOMES_TIERS[tier]}",
            value="\n".join(linhas) or "-",
            inline=False,
        )

    embed.set_thumbnail(url=pessoa.display_avatar.url)
    return embed


def resposta_tierlist_pessoa(temporada, pessoa):
    """Argumentos do followup.send do /tierlist com pessoa: o embed ou um aviso.

    Usa só a última votação fechada e lê o banco somente para leitura.
    """
    if temporada < marcas.PRIMEIRA_TEMPORADA_VOTOS:
        return {"content": f"A tierlist por pessoa só existe a partir de {marcas.PRIMEIRA_TEMPORADA_VOTOS}."}

    fechadas = tierlist_banco.get_votacoes_fechadas(temporada)
    votacao = tierlist_banco.get_dados_votacao(temporada, fechadas[0]["votacao_id"]) if fechadas else None
    if not votacao:
        return {"content": f"Ainda não há votação de tierlist fechada em {temporada}."}

    user_id = str(pessoa.id)
    if user_id not in votacao["votos"]:
        nome = discord.utils.escape_markdown(pessoa.display_name)
        return {
            "content": f"{nome} não votou na última votação fechada ({nome_votacao(votacao)} de {temporada}).",
            "allowed_mentions": discord.AllowedMentions.none(),
        }

    resultado = marcas.calcular_marcas(
        votacao["votos"], votacao["tiers_servidor"], votacao["partidas"], votacao["fechada_em"]
    )
    link = link_votos(temporada, votacao["votacao_id"], user_id)
    return {"embed": embed_marcas(pessoa, temporada, votacao, resultado, link)}


# ----------------------------------------------------------------------------------
# Votação (mensagem privada, passo a passo)

def sufixo_votacao(votacao):
    return f"Brasileirão {votacao['temporada']} · rodada {votacao['rodada_referencia']} {EMOJI_BRASILEIRAO}"


def listar_clubes(ids, temporada):
    ordenados = sorted(ids, key=lambda c: chave_nome_clube(c, temporada))
    return "\n".join(texto_clube(c, temporada) for c in ordenados)


def embed_voto(nome, avatar_url, votacao, tiers, atualizado):
    """Embed público com o voto de uma pessoa. tiers: {clube_id: tier}."""
    temporada = votacao["temporada"]
    prefixo = "Voto atualizado de" if atualizado else "Voto de"
    clubes = sorted(
        ({"clube_id": clube_id, "tier": tier} for clube_id, tier in tiers.items()),
        key=lambda c: chave_nome_clube(c["clube_id"], temporada),
    )
    embed = embed_tierlist(
        f"🗳️ {prefixo} {nome} · {sufixo_votacao(votacao)}",
        clubes,
        temporada=temporada,
    )
    embed.set_thumbnail(url=avatar_url)
    return embed


class TierSelect(discord.ui.Select):
    def __init__(self, parent_view, tier, clubes, pendente=None):
        self.parent_view = parent_view
        self.tier = tier
        tamanho = TAMANHOS_TIERS[tier - 1]
        marcados = set(pendente or [])

        options = [
            discord.SelectOption(label=nome, value=str(clube_id), emoji=emoji or None, default=clube_id in marcados)
            for clube_id, nome, emoji in clubes
        ]

        super().__init__(
            placeholder=f"Tier {tier} · {NOMES_TIERS[tier]}: escolha {tamanho} times",
            min_values=tamanho,
            max_values=tamanho,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        self.parent_view.pendente = [int(v) for v in self.values]
        await self.parent_view.atualizar(interaction)


class VotoTierlistView(discord.ui.View):
    """Cada passo escolhe os times de um tier entre os que sobraram.

    O último tier é completado sozinho com os times restantes.
    """

    def __init__(self, user_id, votacao, clubes, ja_votou):
        super().__init__(timeout=600)
        self.user_id = user_id
        self.votacao = votacao
        self.clubes = clubes
        self.ja_votou = ja_votou
        self.escolhas = {}
        self.pendente = None
        self.montar()

    def restantes(self):
        escolhidos = {c for ids in self.escolhas.values() for c in ids}
        return [c for c in self.clubes if c[0] not in escolhidos]

    def completo(self):
        return len(self.escolhas) == len(TAMANHOS_TIERS) - 1

    def tiers_finais(self):
        tiers = {clube_id: tier for tier, ids in self.escolhas.items() for clube_id in ids}
        if self.completo():
            for clube_id, _, _ in self.restantes():
                tiers[clube_id] = len(TAMANHOS_TIERS)
        return tiers

    def montar(self):
        self.clear_items()

        if self.completo():
            self.add_item(self.botao("Confirmar voto", discord.ButtonStyle.success, self.confirmar))
        else:
            self.add_item(TierSelect(self, len(self.escolhas) + 1, self.restantes(), self.pendente))
            self.add_item(self.botao(
                "Avançar", discord.ButtonStyle.primary, self.avancar,
                disabled=not self.pendente, emoji="➡️",
            ))

        if self.escolhas:
            self.add_item(self.botao("Voltar", discord.ButtonStyle.secondary, self.voltar))
        if self.escolhas or self.pendente:
            self.add_item(self.botao("Recomeçar", discord.ButtonStyle.danger, self.recomecar))

    def botao(self, label, style, callback, disabled=False, emoji=None):
        botao = discord.ui.Button(label=label, style=style, disabled=disabled, emoji=emoji)
        botao.callback = callback
        return botao

    def embed(self):
        embed = discord.Embed(
            title=f"Tierlist do {sufixo_votacao(self.votacao)}",
            description=(
                "Escolha os times de cada tier no menu e clique em Avançar ➡️. O último tier é completado com os times que sobrarem."
                + ("\n\n⚠️ Você já votou nesta votação: o novo voto substitui o anterior." if self.ja_votou else "")
            ),
            color=get_sort_triples_color(),
        )

        temporada = self.votacao["temporada"]
        tiers = self.tiers_finais()
        atual = None if self.completo() else len(self.escolhas) + 1

        for tier, tamanho in enumerate(TAMANHOS_TIERS, start=1):
            ids = [c for c, t in tiers.items() if t == tier]
            if ids:
                valor = listar_clubes(ids, temporada)
            elif tier == atual and self.pendente:
                valor = listar_clubes(self.pendente, temporada) + "\n\nClique em Avançar ➡️ para seguir"
            elif tier == atual:
                valor = f"👉 Escolha {tamanho} times no menu abaixo"
            else:
                valor = f"{tamanho} times"
            embed.add_field(name=f"Tier {tier} · {NOMES_TIERS[tier]}", value=valor, inline=False)

        return embed

    async def interaction_check(self, interaction: discord.Interaction):
        return interaction.user.id == self.user_id

    async def atualizar(self, interaction):
        self.montar()
        await interaction.response.edit_message(embed=self.embed(), view=self)

    async def avancar(self, interaction):
        if self.pendente and len(self.pendente) == TAMANHOS_TIERS[len(self.escolhas)]:
            self.escolhas[len(self.escolhas) + 1] = self.pendente
            self.pendente = None
        await self.atualizar(interaction)

    async def voltar(self, interaction):
        # Volta ao tier anterior com os times já marcados; a escolha pendente atual é descartada.
        if self.escolhas:
            self.pendente = self.escolhas.pop(max(self.escolhas))
        await self.atualizar(interaction)

    async def recomecar(self, interaction):
        self.escolhas = {}
        self.pendente = None
        await self.atualizar(interaction)

    def ja_votou_agora(self):
        """Confere o banco no momento de confirmar; se falhar, usa o valor do início."""
        try:
            return bool(tierlist_banco.usuario_ja_votou(self.votacao["id"], self.user_id))
        except Exception as error:
            print(f"Tierlist: erro ao checar voto anterior: {error}")
            return self.ja_votou

    async def confirmar(self, interaction):
        tiers = self.tiers_finais()

        if not tierlist_banco.validar_tiers(tiers, [c[0] for c in self.clubes]):
            await interaction.response.send_message("❌ Voto incompleto. Use Recomeçar e tente de novo.", ephemeral=True)
            return

        ja_votou_antes = self.ja_votou_agora()

        try:
            tierlist_banco.salvar_voto(self.votacao["id"], self.user_id, tiers)
        except ValueError as e:
            self.clear_items()
            await interaction.response.edit_message(content=f"❌ {e}", embed=self.embed(), view=None)
            self.stop()
            return

        embed = self.embed()
        embed.description = "✅ Voto registrado! Você pode votar de novo enquanto a votação estiver aberta."
        await interaction.response.edit_message(embed=embed, view=None)
        self.stop()

        await self.postar_voto_publico(interaction, tiers, ja_votou_antes)

    async def postar_voto_publico(self, interaction, tiers, atualizado):
        """O voto já está salvo: falha ao postar só avisa a pessoa e vai para o log."""
        if interaction.channel is None:
            print("Tierlist: canal indisponível para postar o voto")
            await interaction.followup.send(AVISO_SEM_POSTAGEM, ephemeral=True)
            return

        embed = embed_voto(
            interaction.user.display_name, interaction.user.display_avatar.url,
            self.votacao, tiers, atualizado,
        )
        try:
            await interaction.channel.send(embed=embed)
        except discord.HTTPException as error:
            print(f"Tierlist: erro ao postar o voto no canal: {error}")
            await interaction.followup.send(AVISO_SEM_POSTAGEM, ephemeral=True)


# ----------------------------------------------------------------------------------

class QuackTierlist(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        tierlist_banco.setup_tierlist_database()

        super().__init__()

    async def sincronizar(self):
        """Baixa o calendário e os placares da temporada (API da ESPN).

        Devolve (temporada, jogos baixados, total da temporada no banco, ids de clubes sem cadastro).
        Só a temporada ativa (TEMPORADA_TIERLIST) é gravada; as outras ficam somente leitura.
        """
        temporada, partidas = await asyncio.to_thread(get_partidas_espn, TEMPORADA_TIERLIST)
        # Lidos logo antes de gravar. Se a leitura falhar, a sincronização é cancelada.
        controlados = await asyncio.to_thread(quack_banco.get_confrontos_controlados, temporada)
        await asyncio.to_thread(tierlist_banco.salvar_partidas, temporada, partidas, controlados)

        ids_clubes = {p["clube_casa_id"] for p in partidas} | {p["clube_visitante_id"] for p in partidas}
        sem_cadastro = clubes_sem_cadastro(ids_clubes, temporada)
        total = await asyncio.to_thread(tierlist_banco.contar_partidas, temporada)
        return temporada, len(partidas), total, sem_cadastro

    async def sincronizar_partidas(self):
        """Usada pelo agendador: erros só vão para o log."""
        try:
            await self.sincronizar()
        except Exception as error:
            print(f"Tierlist: erro ao sincronizar partidas: {error}")

    @app_commands.command(name="tierlist_votar", description="Vote na tierlist dos times do Brasileirão")
    async def tierlist_votar(self, interaction: discord.Interaction):
        votacao = tierlist_banco.get_votacao_aberta()
        if not votacao:
            await interaction.response.send_message("Não há votação de tierlist aberta no momento.", ephemeral=True)
            return

        clubes = tierlist_banco.get_clubes_temporada(votacao["temporada"])
        if len(clubes) != TOTAL_CLUBES:
            await interaction.response.send_message(
                f"❌ Encontrei {len(clubes)} clubes na temporada {votacao['temporada']} (esperado {TOTAL_CLUBES}). "
                f"Confira o cadastro em src/data/{arquivo_times(votacao['temporada'])}.",
                ephemeral=True,
            )
            return

        ja_votou = tierlist_banco.usuario_ja_votou(votacao["id"], interaction.user.id)
        view = VotoTierlistView(interaction.user.id, votacao, clubes, ja_votou)
        await interaction.response.send_message(embed=view.embed(), view=view, ephemeral=True)

    @app_commands.command(name="tierlist", description="Mostra a tierlist atual do servidor")
    @app_commands.describe(
        temporada="Ano da temporada (padrão: a temporada ativa; outros anos só leitura)",
        pessoa="Mostra o voto de uma pessoa na última votação fechada, com os acertos",
    )
    async def tierlist(
        self,
        interaction: discord.Interaction,
        temporada: Optional[int] = None,
        pessoa: Optional[discord.User] = None,
    ):
        await interaction.response.defer()

        temporada = temporada or TEMPORADA_TIERLIST
        # Antes de get_votacao_aberta, que abre o banco ativo com escrita.
        if pessoa:
            await interaction.followup.send(**resposta_tierlist_pessoa(temporada, pessoa))
            return

        votacao = tierlist_banco.get_votacao_aberta()
        aviso = ""
        if votacao and votacao["temporada"] == temporada:
            votantes = tierlist_banco.contar_votantes(votacao["id"])
            contagem = f" ({votantes} votos)" if votantes is not None else ""
            aviso = f"\n\n🗳️ Votação da rodada {votacao['rodada_referencia']} aberta{contagem}. Use /tierlist_votar."

        tierlist = tierlist_banco.get_tierlist_atual(temporada)
        if not tierlist:
            await interaction.followup.send(f"Ainda não há tierlist fechada em {temporada}.{aviso}")
            return

        embed = embed_tierlist(
            f"Tierlist do servidor · Brasileirão {temporada} {EMOJI_BRASILEIRAO}",
            tierlist["clubes"],
            f"Votação da rodada {tierlist['rodada_referencia']} · {tierlist['votantes']} votantes. "
            f"A projeção de pontos está no site, na página Projeção.{aviso}",
            temporada,
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="tierlist_abrir", description="Abre a votação da tierlist (admin)")
    @app_commands.describe(rodada="Rodada de referência (padrão: próxima rodada a ser disputada)")
    async def tierlist_abrir(self, interaction: discord.Interaction, rodada: Optional[int] = None):
        await interaction.response.defer()

        temporada = TEMPORADA_TIERLIST
        # Os jogos só servem para estimar a rodada e para a projeção; a votação usa o
        # cadastro de clubes da temporada, então uma falha aqui não impede a abertura.
        aviso_jogos = ""
        if not tierlist_banco.contar_partidas(temporada):
            try:
                await self.sincronizar()
            except Exception as error:
                print(f"Tierlist: erro ao sincronizar partidas na abertura: {error}")
                aviso_jogos = (
                    f"\n\n⚠️ Não consegui baixar os jogos da ESPN ({error}). A votação abriu mesmo assim; "
                    "a projeção de pontos aparece quando a sincronização funcionar (/tierlist_sincronizar)."
                )

        rodada = rodada or tierlist_banco.get_rodada_atual(temporada)

        try:
            tierlist_banco.abrir_votacao(temporada, rodada)
        except ValueError as e:
            await interaction.followup.send(f"❌ {e}")
            return

        embed = discord.Embed(
            title=f"🗳️ Tierlist do Brasileirão {temporada} · rodada {rodada} {EMOJI_BRASILEIRAO}",
            description=(
                "A votação da tierlist está aberta! Use **/tierlist_votar** e distribua os times:\n"
                + "\n".join(
                    f"**Tier {t}** · {NOMES_TIERS[t]}: {n} times"
                    for t, n in enumerate(TAMANHOS_TIERS, start=1)
                )
                + "\n\nA tierlist do servidor sai da média dos votos e define a projeção de pontos dos times."
            ),
            color=get_sort_triples_color(),
        )

        if aviso_jogos:
            await interaction.followup.send(content=aviso_jogos.strip(), embed=embed)
        else:
            await interaction.followup.send(embed=embed)

        canal = self.bot.guilds[0].get_channel(int(QUACK_BOT_CHANNEL_ID)) if QUACK_BOT_CHANNEL_ID else None
        if canal and canal.id != interaction.channel_id:
            await canal.send(embed=embed)

    @app_commands.command(name="tierlist_fechar", description="Fecha a votação e congela a tierlist (admin)")
    async def tierlist_fechar(self, interaction: discord.Interaction):
        await interaction.response.defer()

        try:
            resultado = tierlist_banco.fechar_votacao()
        except ValueError as e:
            await interaction.followup.send(f"❌ {e}")
            return

        embed = embed_tierlist(
            f"Tierlist fechada · Brasileirão {resultado['temporada']} · rodada {resultado['rodada_referencia']} {EMOJI_BRASILEIRAO}",
            resultado["consenso"],
            f"{resultado['votantes']} votantes. A partir de agora, esta tierlist vale para a projeção dos jogos.",
            temporada=resultado["temporada"],
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="tierlist_sincronizar", description="Sincroniza os jogos do Brasileirão com a ESPN (admin)")
    async def tierlist_sincronizar(self, interaction: discord.Interaction):
        await interaction.response.defer()

        try:
            temporada, baixados, total, sem_cadastro = await self.sincronizar()
        except ValueError as error:
            await interaction.followup.send(f"❌ Sincronização cancelada: {error}")
            return
        except Exception as error:
            await interaction.followup.send(f"❌ Erro ao sincronizar: {error}")
            return

        mensagem = f"✅ {baixados} jogos da temporada {temporada} sincronizados ({total} no total da temporada)."
        if sem_cadastro:
            ids = ", ".join(str(c) for c in sem_cadastro)
            mensagem += f"\n⚠️ Clubes sem cadastro em {arquivo_times(temporada)} (aparecem como \"Clube ID\"): {ids}."
        if total > TOTAL_JOGOS_TEMPORADA:
            mensagem += (
                f"\n⚠️ A temporada tem {total} jogos, mais que os {TOTAL_JOGOS_TEMPORADA} esperados: "
                "pode haver jogos duplicados (ID trocado pela ESPN)."
            )
        await interaction.followup.send(mensagem)


async def setup(bot):
    await bot.add_cog(QuackTierlist(bot))
