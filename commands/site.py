import os
from aiohttp import web
from discord.ext import commands

from src.site.rotas import avisar_temporadas_divergentes, criar_app


class Site(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.runner = None

        super().__init__()

    async def cog_load(self):
        avisar_temporadas_divergentes()
        porta = int(os.getenv('SITE_PORT') or '80')

        # Limite maior que o padrão (8190 bytes) para não recusar pedidos
        # de navegadores com muitos cookies no mesmo domínio.
        self.runner = web.AppRunner(
            criar_app(self.bot),
            max_field_size=32768,
            max_line_size=32768,
        )
        await self.runner.setup()

        try:
            await web.TCPSite(self.runner, '0.0.0.0', porta).start()
            print(f'Site do Quack Bet rodando na porta {porta}')
        except OSError as error:
            # Porta ocupada ou sem permissão: o bot continua funcionando sem o site.
            print(f'Erro ao iniciar o site na porta {porta}: {error}')
            await self.runner.cleanup()
            self.runner = None

    async def cog_unload(self):
        if self.runner:
            await self.runner.cleanup()
            self.runner = None


async def setup(bot):
    await bot.add_cog(Site(bot))
