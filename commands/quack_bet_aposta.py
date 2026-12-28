import asyncio
import os
import discord
from discord.ext import commands
from discord import app_commands
from src.utils.clubes_br import titulo_confronto
from src.utils.rodadas_br import texto_com_rodada
from src.utils.triples_colors import get_sort_triples_color

from src.quack_bet import quack_banco

QUACK_BOT_CHANNEL_ID = os.getenv('QUACK_BOT_CHANNEL_ID')

QUACK_MOD_ROLE_ID = 1445483604992987267


def titulo_jogo(clube_casa, clube_visitante, partida_data):
    temporada = quack_banco.temporada_do_jogo(partida_data)
    return titulo_confronto(clube_casa, clube_visitante, temporada)


def com_rodada_acima(rodada, texto):
    """Para mensagem sem data: "Rodada N" numa linha própria antes do texto."""
    return "\n".join(linha for linha in (texto_com_rodada(rodada), texto) if linha)


def montar_embed_jogo(jogo, remarcado=False):
    """Embed da mensagem de palpites, usado ao postar e ao atualizar a data."""
    descricao = texto_com_rodada(jogo['rodada'], jogo['partida_data'])
    if remarcado:
        descricao += "\nJogo remarcado: palpite de novo, os palpites anteriores não valem"

    embed = discord.Embed(
        title=titulo_jogo(jogo['clube_casa_id'], jogo['clube_visitante_id'], jogo['partida_data']),
        description=descricao,
        color=get_sort_triples_color()
    )
    embed.set_footer(text=f"ID: {jogo['partida_id']}")
    return embed


def montar_embed_adiado(jogo):
    """Embed que substitui a mensagem de um jogo apagado por adiamento."""
    descricao = "Jogo adiado: os palpites não valem"
    nova_data = f"Nova data: {jogo['nova_data']}" if jogo['nova_data'] else ""
    linha_do_jogo = texto_com_rodada(jogo['rodada'], nova_data)
    if linha_do_jogo:
        descricao += f"\n{linha_do_jogo}"

    return discord.Embed(
        title=titulo_jogo(jogo['clube_casa'], jogo['clube_visitante'], jogo['partida_data']),
        description=descricao,
        color=get_sort_triples_color()
    )


class QuackBetApostas(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Sincronizar, editar, fechar e postar nunca rodam ao mesmo tempo (rotina e /catalogar_jogos).
        self.trava_jogos = asyncio.Lock()
        # jogos.id das mensagens postadas que ainda precisam mostrar a data/ID novos.
        self.embeds_pendentes = set()
        # jogos.id -> jogo apagado por adiamento cuja mensagem ainda precisa ser editada.
        self.adiados_pendentes = {}
        # (casa, visitante) dos jogos apagados: a repostagem avisa que é remarcado.
        self.confrontos_remarcados = set()

        super().__init__()

    async def rotina_quack_bet(self, postar=True):
        """Sincroniza com a ESPN, atualiza as mensagens, fecha os palpites e posta os jogos.

        Cada etapa trata o próprio erro, para uma falha não impedir as seguintes.
        """
        async with self.trava_jogos:
            etapas = [
                self._sincronizar_jogos,
                self.editar_mensagens_adiadas,
                self.editar_embeds_pendentes,
                self.fechar_palpites,
            ]
            if postar:
                etapas.append(self.postar_jogos)

            for etapa in etapas:
                try:
                    await etapa()
                except Exception as e:
                    print(f"[rotina_quack_bet] ERRO em {etapa.__name__}: {e!r}")

    async def _sincronizar_jogos(self):
        """Chamar com a trava. Devolve a quantidade de jogos novos."""
        novos, alterados, apagados = await asyncio.to_thread(quack_banco.catalogar_novos_jogos)
        self.embeds_pendentes.update(
            jogo["id"] for jogo in alterados
            if jogo["status"] in quack_banco.STATUS_COM_PALPITES and jogo["message_id"]
        )
        for jogo in apagados:
            self.embeds_pendentes.discard(jogo["id"])
            self.confrontos_remarcados.add((jogo["clube_casa"], jogo["clube_visitante"]))
            if jogo["message_id"]:
                self.adiados_pendentes[jogo["id"]] = jogo
        return novos

    def _embed_do_jogo(self, jogo):
        confronto = (jogo["clube_casa_id"], jogo["clube_visitante_id"])
        return montar_embed_jogo(jogo, remarcado=confronto in self.confrontos_remarcados)

    async def _editar_mensagem(self, jogo_id, preparar):
        """Troca o embed da mensagem. Devolve False se vale tentar de novo no próximo ciclo.

        preparar() devolve (message_id, embed), ou None se o jogo não existe mais. Ela é chamada
        aqui dentro para que o erro de um jogo não interrompa a edição dos outros.
        """
        try:
            preparado = preparar()
            if preparado is None:
                print(f"[embed] AVISO: jogo id={jogo_id} não existe mais no banco; nada a editar.")
                return True

            message_id, embed = preparado
            channel = self.bot.guilds[0].get_channel(int(QUACK_BOT_CHANNEL_ID))
            mensagem = await channel.fetch_message(int(message_id))
            await mensagem.edit(embed=embed)
        except (discord.NotFound, discord.Forbidden) as e:
            print(f"[embed] AVISO: desistindo de editar a mensagem do jogo id={jogo_id}: {e}")
        except Exception as e:
            print(f"[embed] ERRO ao editar o jogo id={jogo_id}, tento no próximo ciclo: {e!r}")
            return False

        return True

    def _preparar_edicao_de_data(self, jogo_id):
        jogo = quack_banco.get_jogo(jogo_id)
        if jogo is None:
            return None

        return jogo["message_id"], self._embed_do_jogo(jogo)

    async def editar_embeds_pendentes(self):
        for jogo_id in sorted(self.embeds_pendentes):
            if await self._editar_mensagem(jogo_id, lambda: self._preparar_edicao_de_data(jogo_id)):
                self.embeds_pendentes.discard(jogo_id)

    async def editar_mensagens_adiadas(self):
        for jogo_id, jogo in sorted(self.adiados_pendentes.items()):
            if await self._editar_mensagem(jogo_id, lambda: (jogo["message_id"], montar_embed_adiado(jogo))):
                del self.adiados_pendentes[jogo_id]

    @app_commands.command(description='catalogar jogos')
    async def catalogar_jogos(self, interaction: discord.Interaction):
        await interaction.response.defer()

        async with self.trava_jogos:
            try:
                novos_jogos = await self._sincronizar_jogos()
            except Exception as e:
                print(f"[catalogar_jogos] ERRO: {e!r}")
                await interaction.followup.send(f"❌ Erro ao catalogar os jogos: {e}")
                return

            await self.editar_mensagens_adiadas()
            await self.editar_embeds_pendentes()

        embed = discord.Embed(
            title="Quack Bet • Jogos Catalogados <:brasileirao:1417954810803523795>",
            color=get_sort_triples_color()
        )

        embed.add_field(
            name=f"Jogos Catalogados",
            value=f"{novos_jogos} novos jogos",
            inline=False
        )

        await interaction.followup.send(embed=embed)

    @app_commands.command(name="registrar_resultado", description="Registra o resultado de um jogo e pontua os usuários")
    @app_commands.describe(
        partida_id="ID da partida",
        resultado="Resultado do jogo: 1, E ou 2"
    )
    async def registrar_resultado(self, interaction: discord.Interaction, partida_id: int, resultado: str):
        await interaction.response.defer()

        if resultado not in ("1", "E", "2"):
            await interaction.followup.send("❌ Resultado inválido. Use apenas: 1, E ou 2.")
            return

        try:
            res = await quack_banco.registrar_resultado(partida_id, resultado)
        except ValueError as e:
            await interaction.followup.send(f"❌ Erro: {e}")
            return
        
        embed = discord.Embed(
            title=titulo_jogo(res['clube_casa'], res['clube_visitante'], res['partida_data']),
            description=com_rodada_acima(res['rodada'], "Jogo com resultado registrado"),
            color=0x1abc9c
        )
        embed.add_field(name="Resultado", value=f"**{resultado}**", inline=False)
        embed.add_field(
            name="Acertos",
            value=f"{res['acertadores']} usuários ganharam **{res['pontos_distribuidos']:.0f} pontos**",
            inline=False
        )
        embed.set_footer(text=f"ID: {res['partida_id']}")

        await interaction.followup.send(embed=embed)

    @app_commands.command(name="arquivar_jogo", description="Arquiva um jogo sem resultado (só quack mod)")
    @app_commands.describe(partida_id="ID da partida")
    @app_commands.checks.has_role(QUACK_MOD_ROLE_ID)
    async def arquivar_jogo(self, interaction: discord.Interaction, partida_id: int):
        await interaction.response.defer()

        try:
            res = quack_banco.arquivar_jogo(partida_id)
        except ValueError as e:
            await interaction.followup.send(f"❌ Erro: {e}")
            return

        embed = discord.Embed(
            title=titulo_jogo(res['clube_casa'], res['clube_visitante'], res['partida_data']),
            description=com_rodada_acima(res['rodada'], "Jogo arquivado sem resultado"),
            color=get_sort_triples_color()
        )
        embed.add_field(name="Status anterior", value=str(res['status_anterior']), inline=False)
        embed.add_field(
            name="Palpites",
            value=f"Palpites mantidos: {res['total_palpites']}, ninguém pontuou",
            inline=False
        )
        embed.set_footer(text=f"ID: {res['partida_id']}")

        await interaction.followup.send(embed=embed)

    @arquivar_jogo.error
    async def arquivar_jogo_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, (app_commands.MissingRole, app_commands.NoPrivateMessage)):
            await interaction.response.send_message("❌ Só quack mods podem arquivar jogos.", ephemeral=True)
            return
        raise error

    async def postar_jogos(self):
        guild = self.bot.guilds[0]
        channel = guild.get_channel(int(QUACK_BOT_CHANNEL_ID))

        for jogo in quack_banco.get_jogos_postagem():
            try:
                mensagem = await channel.send(embed=self._embed_do_jogo(jogo))

                for emoji in ["1️⃣", "🇪", "2️⃣"]:
                    await mensagem.add_reaction(emoji)

                quack_banco.atualizar_message_id(jogo['partida_id'], mensagem.id)
            except Exception as e:
                print(f"[postagem] ERRO na partida {jogo['partida_id']}: {e!r}")

    async def fechar_palpites(self):
        guild = self.bot.guilds[0]
        channel = guild.get_channel(int(QUACK_BOT_CHANNEL_ID))
        """ bot = self.bot
        thread = bot.get_channel(1466162540244631776) """

        jogos = await quack_banco.processar_palpites(self.bot)

        for jogo in jogos:
            partida_id = jogo["partida_id"]
            palpites = jogo["palpites"]

            embed = discord.Embed(
                title=titulo_jogo(jogo['clube_casa'], jogo['clube_visitante'], jogo['partida_data']),
                description=com_rodada_acima(jogo['rodada'], "Os palpites desse jogo foram encerrados!"),
                color=0x1abc9c
            )

            embed.set_footer(text=f"ID: {partida_id}")

            embed.add_field(
                name="Palpites",
                value=f"1️⃣ → {palpites['1']}\n"
                    f"🇪 → {palpites['E']}\n"
                    f"2️⃣ → {palpites['2']}",
                inline=False
            )

            try:
                await channel.send(embed=embed)
            except Exception as e:
                print(f"[fechamento] ERRO ao avisar a partida {partida_id}: {e!r}")
            """ await thread.send(embed=embed) """

    @app_commands.command(name="listar_jogos", description="Lista jogos pelo status")
    @app_commands.describe(
        status="Status do jogo: 0=Cadastrado, 1=Postado, 2=Palpites encerrados, 3=Finalizado, 4=Arquivado"
    )
    async def listar_jogos(self, interaction: discord.Interaction, status: int):
        await interaction.response.defer()

        if status not in (0, 1, 2, 3, quack_banco.STATUS_ARQUIVADO):
            await interaction.followup.send("❌ Status inválido. Use apenas: 0, 1, 2, 3 ou 4.")
            return

        jogos = quack_banco.get_jogos_por_status(status)

        if not jogos:
            await interaction.followup.send("📭 Nenhum jogo encontrado com esse status.")
            return

        status_map = {
            0: "Cadastrados",
            1: "Postados",
            2: "Palpites encerrados",
            3: "Finalizados",
            quack_banco.STATUS_ARQUIVADO: "Arquivados"
        }

        embed = discord.Embed(
            title=f"Quack Bet • Jogos {status_map[status]}",
            color=get_sort_triples_color()
        )

        for jogo in jogos[:20]:
            embed.add_field(
                name=titulo_jogo(jogo['clube_casa'], jogo['clube_visitante'], jogo['partida_data']),
                value=(
                    f"📅 {texto_com_rodada(jogo['rodada'], jogo['partida_data'])} "
                    f"| 🆔 {jogo['partida_id']} {jogo['message_id']}"
                ),
                inline=False
            )

        await interaction.followup.send(embed=embed)


    @app_commands.command(name="listar_usuarios", description="Lista todos os usuários cadastrados")
    async def listar_usuarios(self, interaction: discord.Interaction):
        await interaction.response.defer()

        usuarios = quack_banco.get_usuarios()

        if not usuarios:
            await interaction.followup.send("📭 Nenhum usuário encontrado.")
            return

        embed = discord.Embed(
            title="Quack Bet • Usuários",
            color=get_sort_triples_color()
        )

        for i, usuario in enumerate(usuarios[:20], start=1):
            embed.add_field(
                name=f"{i}. Usuário ID: {usuario['id']}",
                value=f"⭐ Pontos: {usuario['pontos']:.0f} | 🎯 Acertos: {usuario['acertos']}",
                inline=False
            )

        await interaction.followup.send(embed=embed)


    """ @app_commands.command(name="atualizar_usuario", description="Atualiza os pontos e acertos de um usuário")
    @app_commands.describe(
        user_id="ID do usuário",
        pontos="Novo total de pontos",
        acertos="Novo total de acertos"
    )
    async def atualizar_usuario(self, interaction: discord.Interaction, user_id: str, pontos: float, acertos: int):
        await interaction.response.defer(ephemeral=True)

        try:
            usuario = quack_banco.atualizar_usuario(user_id, pontos, acertos)
        except ValueError as e:
            await interaction.followup.send(f"❌ Erro: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="Quack Bet • Usuário Atualizado",
            color=get_sort_triples_color()
        )
        embed.add_field(name="Usuário", value=f"<@{usuario['id']}> ({usuario['id']})", inline=False)
        embed.add_field(name="Pontos", value=str(usuario['pontos']), inline=True)
        embed.add_field(name="Acertos", value=str(usuario['acertos']), inline=True)

        await interaction.followup.send(embed=embed, ephemeral=True) """


    @app_commands.command(name="listar_palpites", description="Lista os palpites de um jogo")
    @app_commands.describe(jogo_id="ID do jogo no banco")
    async def listar_palpites(self, interaction: discord.Interaction, jogo_id: int):
        await interaction.response.defer(ephemeral=True)

        palpites = await quack_banco.listar_palpites_jogo(jogo_id)

        if not palpites:
            await interaction.followup.send("Nenhum palpite encontrado para este jogo.")
            return

        jogo = quack_banco.get_jogo(jogo_id)
        rodada = texto_com_rodada(jogo["rodada"] if jogo else None)
        titulo = " · ".join(parte for parte in (f"Palpites do jogo {jogo_id}", rodada) if parte)

        texto = f"📊 **{titulo}:**\n\n"
        for user_id, palpite in palpites:
            texto += f"• <@{user_id}> → `{palpite}`\n"

        await interaction.followup.send(texto)


async def setup(bot):
    await bot.add_cog(QuackBetApostas(bot))