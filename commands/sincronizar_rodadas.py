"""TEMPORÁRIO: comando /sincronizar_rodadas, para usar uma vez e remover.

Para remover, apagar este arquivo e src/quack_bet/sincronizar_rodadas.py; nenhum outro os importa.
"""
import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from commands.quack_bet_aposta import QUACK_MOD_ROLE_ID, titulo_jogo
from src.quack_bet import quack_banco
from src.quack_bet.sincronizar_rodadas import sincronizar_rodadas
from src.utils.triples_colors import get_sort_triples_color

# Limite do Discord para a descrição de um embed.
LIMITE_DA_DESCRICAO = 4096


def listar_com_limite(linhas, limite):
    """Junta as linhas; se passar do limite, corta e termina com "e mais N"."""
    for exibidas in range(len(linhas), -1, -1):
        resto = len(linhas) - exibidas
        texto = "\n".join(linhas[:exibidas] + ([f"e mais {resto}"] if resto else []))
        if len(texto) <= limite:
            break

    return texto


def montar_embed_resumo(atualizados, ja_certos, sem_rodada):
    embed = discord.Embed(
        title="Quack Bet • Rodadas sincronizadas <:brasileirao:1417954810803523795>",
        color=get_sort_triples_color()
    )
    embed.add_field(name="Atualizados", value=str(len(atualizados)), inline=True)
    embed.add_field(name="Já estavam certos", value=str(ja_certos), inline=True)
    embed.add_field(name="Sem rodada", value=str(len(sem_rodada)), inline=True)

    if sem_rodada:
        linhas = ["**Jogos sem rodada:**"] + [
            f"{titulo_jogo(jogo['clube_casa'], jogo['clube_visitante'], jogo['partida_data'])} "
            f"(ID {jogo['partida_id']})"
            for jogo in sem_rodada
        ]
        embed.description = listar_com_limite(linhas, LIMITE_DA_DESCRICAO)

    return embed


class SincronizarRodadas(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

        super().__init__()

    @app_commands.command(name="sincronizar_rodadas", description="Grava a rodada nos jogos (só quack mod)")
    @app_commands.checks.has_role(QUACK_MOD_ROLE_ID)
    async def comando_sincronizar_rodadas(self, interaction: discord.Interaction):
        await interaction.response.defer()

        apostas = self.bot.get_cog("QuackBetApostas")
        if apostas is None:
            await interaction.followup.send("❌ O Quack Bet não está carregado. Nada foi gravado.")
            return

        async with apostas.trava_jogos:
            try:
                atualizados, ja_certos, sem_rodada = await asyncio.to_thread(sincronizar_rodadas)
            except Exception as e:
                print(f"[sincronizar_rodadas] ERRO: {e!r}")
                await interaction.followup.send(f"❌ Erro ao sincronizar as rodadas: {e}\nNada foi gravado.")
                return

            # Falha na edição fica pendente e a rotina tenta de novo.
            apostas.embeds_pendentes.update(
                jogo["id"] for jogo in atualizados
                if jogo["status"] in quack_banco.STATUS_COM_PALPITES and jogo["message_id"]
            )
            await apostas.editar_embeds_pendentes()

        await interaction.followup.send(embed=montar_embed_resumo(atualizados, ja_certos, sem_rodada))

    @comando_sincronizar_rodadas.error
    async def sincronizar_rodadas_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, (app_commands.MissingRole, app_commands.NoPrivateMessage)):
            await interaction.response.send_message("❌ Só quack mods podem sincronizar as rodadas.", ephemeral=True)
            return
        raise error


async def setup(bot):
    await bot.add_cog(SincronizarRodadas(bot))
