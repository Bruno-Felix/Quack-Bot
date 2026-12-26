import asyncio
import schedule

from src.guess.guess_logic import select_idol_guess_for_today

async def scheduler_tasks(bot):
    print('---------\nSchedule Sincronizado!!\n---------')

    cartola_cog = bot.get_cog("Cartola")
    quack_bet_aposta_cog = bot.get_cog("QuackBetApostas")
    quack_bet_copa_cog = bot.get_cog("QuackBetCopa")
    quack_tierlist_cog = bot.get_cog("QuackTierlist")

    schedule.every().hour.at(":00").do(lambda: asyncio.create_task(cartola_cog.call_rodada_cartola()))

    schedule.every().day.at("03:00").do(lambda: asyncio.create_task(select_idol_guess_for_today()))
    schedule.every().day.at("15:00").do(lambda: asyncio.create_task(select_idol_guess_for_today()))
    schedule.every().day.at("21:00").do(lambda: asyncio.create_task(select_idol_guess_for_today()))
    
    schedule.every().hour.at(":00").do(lambda: asyncio.create_task(quack_bet_aposta_cog.rotina_quack_bet()))
    schedule.every().hour.at(":30").do(lambda: asyncio.create_task(quack_bet_aposta_cog.rotina_quack_bet(postar=False)))

    schedule.every().hour.at(":00").do(lambda: asyncio.create_task(quack_bet_copa_cog.fechar_palpites_copa()))
    schedule.every().hour.at(":30").do(lambda: asyncio.create_task(quack_bet_copa_cog.fechar_palpites_copa()))

    schedule.every().hour.at(":15").do(lambda: asyncio.create_task(quack_tierlist_cog.sincronizar_partidas()))

    while True:
        schedule.run_pending()
        await asyncio.sleep(1)