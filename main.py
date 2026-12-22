import os
import discord
from os.path import join, dirname
from dotenv import load_dotenv
from discord.ext import commands

from src.schedule import scheduler_tasks
from src.utils import bancos

dotenv_path = join(dirname(__file__), '.env')
load_dotenv(dotenv_path)

bancos.avisar_bancos_fora_de_data()
bancos.preparar_pastas()

DISCORD_TOKEN = os.environ.get('DISCORD_TOKEN')

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

async def load_commands():
    print('----------------------------')
    print('Comandos sincronizados:')
    for arquivo in os.listdir('commands'):
        if arquivo.endswith('.py'):
            print(f'- {arquivo[:-3]}')

            await bot.load_extension(f'commands.{arquivo[:-3]}')
    print('----------------------------')


@bot.event
async def on_ready():
    try:
        await load_commands()

        synced = await bot.tree.sync()

        print(f'\nQuack Bot pronta!! Conectado como {bot.user}')
        print(f'{len(synced)} comandos sincronizados')

        bot.loop.create_task(scheduler_tasks(bot))
    except Exception as error:
        print(error)


bot.run(DISCORD_TOKEN)
