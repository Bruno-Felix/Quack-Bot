import asyncio
import os
from functools import partial
import discord
from discord.ext import commands
from discord import app_commands
from src.utils.clubes_br import nome_clube, titulo_confronto
from src.utils.rodadas_br import texto_com_rodada
from src.utils.triples_colors import get_sort_triples_color

from src.quack_bet import quack_banco, resultados

QUACK_BOT_CHANNEL_ID = os.getenv('QUACK_BOT_CHANNEL_ID')

QUACK_MOD_ROLE_ID = 1445483604992987267

SEGUNDOS_PARA_CONFIRMAR = 120
# Mantém cada embed de aviso dentro dos limites do Discord.
AVISOS_POR_MENSAGEM = 10
TAMANHO_MAXIMO_DO_MOTIVO = 300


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


def texto_placar(jogo):
    temporada = quack_banco.temporada_do_jogo(jogo['partida_data'])
    return (
        f"{nome_clube(jogo['clube_casa'], temporada)} **{jogo['gols_casa']} x {jogo['gols_visitante']}** "
        f"{nome_clube(jogo['clube_visitante'], temporada)}"
    )


def montar_embed_resultado(registro):
    """Mensagem pública de um resultado registrado, automático ou na mão."""
    descricao = "Jogo com resultado registrado"
    if registro['origem'] == resultados.ORIGEM_MANUAL:
        descricao += " na mão"

    embed = discord.Embed(
        title=titulo_jogo(registro['clube_casa'], registro['clube_visitante'], registro['partida_data']),
        description=com_rodada_acima(registro['rodada'], descricao),
        color=get_sort_triples_color()
    )
    embed.add_field(name="Placar", value=texto_placar(registro), inline=False)
    embed.add_field(name="Resultado", value=f"**{registro['resultado']}**", inline=False)
    embed.add_field(
        name="Acertos",
        value=f"{registro['acertadores']} usuários ganharam **{registro['pontos_distribuidos']:.0f} pontos**",
        inline=False
    )
    embed.set_footer(text=f"ID: {registro['partida_id']}")
    return embed


def montar_embed_confirmacao(jogo):
    """Prévia mostrada só ao mod antes de gravar um resultado na mão."""
    embed = discord.Embed(
        title=titulo_jogo(jogo['clube_casa'], jogo['clube_visitante'], jogo['partida_data']),
        description=com_rodada_acima(
            jogo['rodada'], "⚠️ Confira antes de confirmar: depois de registrado, **não há como corrigir**."
        ),
        color=get_sort_triples_color()
    )
    embed.add_field(name="Placar", value=texto_placar(jogo), inline=False)
    embed.add_field(name="Resultado", value=f"**{jogo['resultado']}**", inline=False)
    embed.set_footer(text=f"ID: {jogo['partida_id']}")
    return embed


def montar_embed_avisos(avisos):
    embed = discord.Embed(
        title="Quack Bet • Jogos sem resultado",
        description="O bot continua tentando. Um quack mod já pode usar `/registrar_resultado`.",
        color=get_sort_triples_color()
    )
    for aviso in avisos:
        jogo = aviso['jogo']
        linha = f"ID: {jogo['partida_id']} · {aviso['motivo'][:TAMANHO_MAXIMO_DO_MOTIVO]}"
        embed.add_field(
            name=titulo_jogo(jogo['clube_casa'], jogo['clube_visitante'], jogo['partida_data']),
            value=texto_com_rodada(jogo['rodada'], linha),
            inline=False
        )
    return embed


class ConfirmacaoResultadoView(discord.ui.View):
    """Confirmar ou cancelar um resultado manual. Só quem usou o comando pode clicar."""

    def __init__(self, cog, autor_id, jogo):
        super().__init__(timeout=SEGUNDOS_PARA_CONFIRMAR)
        self.cog = cog
        self.autor_id = autor_id
        self.jogo = jogo
        self.mensagem: discord.WebhookMessage | None = None

    async def interaction_check(self, interaction: discord.Interaction):
        return interaction.user.id == self.autor_id

    @discord.ui.button(label="Confirmar", style=discord.ButtonStyle.danger)
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.is_finished():
            return
        self.stop()
        # Responde antes: a rotina pode estar com a trava por mais de 3 segundos.
        await interaction.response.edit_message(content="Registrando...", view=None)
        texto = await self.cog.registrar_manual(self.jogo, interaction.user.id)
        await interaction.edit_original_response(content=texto)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.is_finished():
            return
        self.stop()
        await interaction.response.edit_message(content="Cancelado. Nada foi gravado.", embed=None, view=None)

    async def on_timeout(self):
        if self.mensagem is None:
            return
        try:
            await self.mensagem.edit(content="Confirmação expirada. Nada foi gravado.", embed=None, view=None)
        except discord.HTTPException as e:
            print(f"[registrar_resultado] ERRO ao expirar a confirmação: {e!r}")


class QuackBetApostas(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Sincronizar, editar, fechar, registrar, arquivar e postar nunca rodam ao mesmo tempo.
        self.trava_jogos = asyncio.Lock()
        # Resultados gravados cuja mensagem ainda não saiu no canal.
        self.resultados_pendentes = []
        # Jogos sem resultado a avisar no ciclo atual.
        self.avisos_do_ciclo = []
        # jogos.id das mensagens postadas que ainda precisam mostrar a data/ID novos.
        self.embeds_pendentes = set()
        # jogos.id -> jogo apagado por adiamento cuja mensagem ainda precisa ser editada.
        self.adiados_pendentes = {}
        # (casa, visitante) dos jogos apagados: a repostagem avisa que é remarcado.
        self.confrontos_remarcados = set()

        super().__init__()

    async def rotina_quack_bet(self, postar=True):
        """Sincroniza com a ESPN, atualiza as mensagens, fecha os palpites, registra os
        resultados e posta os jogos.

        Cada etapa trata o próprio erro, para uma falha não impedir as seguintes.
        """
        async with self.trava_jogos:
            # Os resultados usam só a consulta deste ciclo.
            leitura, falha = None, None
            try:
                _, leitura = await self._sincronizar_jogos()
            except Exception as e:
                falha = e
                print(f"[rotina_quack_bet] ERRO em _sincronizar_jogos: {e!r}")

            self.avisos_do_ciclo = []
            etapas = [
                self.editar_mensagens_adiadas,
                self.editar_embeds_pendentes,
                self.fechar_palpites,
                partial(self.registrar_resultados, leitura, falha),
                self.enviar_resultados_pendentes,
                self.enviar_avisos,
            ]
            if postar:
                etapas.append(self.postar_jogos)

            for etapa in etapas:
                try:
                    await etapa()
                except Exception as e:
                    nome = getattr(etapa, "func", etapa).__name__
                    print(f"[rotina_quack_bet] ERRO em {nome}: {e!r}")

    async def _sincronizar_jogos(self):
        """Chamar com a trava. Devolve a quantidade de jogos novos e o que foi lido da ESPN."""
        novos, alterados, apagados, leitura = await asyncio.to_thread(quack_banco.catalogar_novos_jogos)
        self.embeds_pendentes.update(
            jogo["id"] for jogo in alterados
            if jogo["status"] in quack_banco.STATUS_COM_PALPITES and jogo["message_id"]
        )
        for jogo in apagados:
            self.embeds_pendentes.discard(jogo["id"])
            self.confrontos_remarcados.add((jogo["clube_casa"], jogo["clube_visitante"]))
            if jogo["message_id"]:
                self.adiados_pendentes[jogo["id"]] = jogo
        return novos, leitura

    def _canal(self):
        return self.bot.guilds[0].get_channel(int(QUACK_BOT_CHANNEL_ID))

    async def registrar_resultados(self, leitura, falha):
        """Chamar com a trava. Grava o que a ESPN confirmou e separa os avisos do ciclo."""
        registros, avisos = await asyncio.to_thread(resultados.processar_resultados, leitura, falha)
        self.resultados_pendentes.extend(registros)
        self.avisos_do_ciclo = avisos

    async def enviar_resultados_pendentes(self):
        """Chamar com a trava. O que não sair fica para o próximo ciclo."""
        for registro in list(self.resultados_pendentes):
            try:
                await self._canal().send(embed=montar_embed_resultado(registro))
            except Exception as e:
                print(f"[resultado] ERRO ao publicar o jogo id={registro['id']}, tento no próximo ciclo: {e!r}")
                continue
            self.resultados_pendentes.remove(registro)

    async def enviar_avisos(self):
        for inicio in range(0, len(self.avisos_do_ciclo), AVISOS_POR_MENSAGEM):
            avisos = self.avisos_do_ciclo[inicio:inicio + AVISOS_POR_MENSAGEM]
            await self._canal().send(embed=montar_embed_avisos(avisos))
            resultados.marcar_avisados(avisos)

    async def registrar_manual(self, jogo, autor_id):
        """Valida de novo sob a trava, grava e publica. Devolve o texto da resposta ao mod."""
        async with self.trava_jogos:
            try:
                atual = await asyncio.to_thread(
                    resultados.validar_manual, jogo['partida_id'], jogo['gols_casa'], jogo['gols_visitante']
                )
                if atual['id'] != jogo['id']:
                    raise ValueError("O jogo mudou depois da confirmação. Use o comando de novo.")

                registro = await asyncio.to_thread(
                    resultados.registrar,
                    atual['id'], atual['gols_casa'], atual['gols_visitante'], resultados.ORIGEM_MANUAL, autor_id
                )
            except Exception as e:
                print(f"[registrar_resultado] ERRO na partida {jogo['partida_id']}: {e!r}")
                return f"❌ Erro: {str(e).rstrip('.')}. Nada foi gravado."

            self.resultados_pendentes.append(registro)
            await self.enviar_resultados_pendentes()

            if registro in self.resultados_pendentes:
                return "✅ Resultado registrado. Não consegui publicar no canal; tento de novo no próximo ciclo."
            return "✅ Resultado registrado e publicado no canal."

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
                novos_jogos, _ = await self._sincronizar_jogos()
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

    @app_commands.command(name="registrar_resultado", description="Registra o placar de um jogo (só quack mod)")
    @app_commands.describe(
        partida_id="ID da partida",
        gols_casa="Gols do mandante",
        gols_visitante="Gols do visitante"
    )
    @app_commands.checks.has_role(QUACK_MOD_ROLE_ID)
    async def registrar_resultado(
        self,
        interaction: discord.Interaction,
        partida_id: int,
        gols_casa: app_commands.Range[int, 0, None],
        gols_visitante: app_commands.Range[int, 0, None],
    ):
        await interaction.response.defer(ephemeral=True)

        try:
            jogo = await asyncio.to_thread(resultados.validar_manual, partida_id, gols_casa, gols_visitante)
        except Exception as e:
            print(f"[registrar_resultado] recusado, partida {partida_id}: {e!r}")
            await interaction.followup.send(f"❌ Erro: {e}", ephemeral=True)
            return

        view = ConfirmacaoResultadoView(self, interaction.user.id, jogo)
        view.mensagem = await interaction.followup.send(
            embed=montar_embed_confirmacao(jogo), view=view, ephemeral=True, wait=True
        )

    @registrar_resultado.error
    async def registrar_resultado_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, (app_commands.MissingRole, app_commands.NoPrivateMessage)):
            await interaction.response.send_message("❌ Só quack mods podem registrar resultados.", ephemeral=True)
            return
        raise error

    @app_commands.command(name="arquivar_jogo", description="Arquiva um jogo sem resultado (só quack mod)")
    @app_commands.describe(partida_id="ID da partida")
    @app_commands.checks.has_role(QUACK_MOD_ROLE_ID)
    async def arquivar_jogo(self, interaction: discord.Interaction, partida_id: int):
        await interaction.response.defer()

        async with self.trava_jogos:
            try:
                res = await asyncio.to_thread(quack_banco.arquivar_jogo, partida_id)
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

                if not quack_banco.atualizar_message_id(jogo['partida_id'], mensagem.id):
                    # O jogo saiu do status 0 durante a postagem: a mensagem não vale.
                    print(f"[postagem] AVISO: partida {jogo['partida_id']} mudou de status; mensagem removida.")
                    await mensagem.delete()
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