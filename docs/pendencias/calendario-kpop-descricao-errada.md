# A descrição do `/calendario_kpop` diz "do dia", mas o comando mostra o mês
- Tipo: bug
- Gravidade: baixa
- Origem: #46, 26/12/2026
- Onde: `commands/music.py`, decorador de `calendario_kpop`

**O que acontece:** A descrição é "Veja os lançamentos de kpop do dia", mas o comando chama `get_month_kpop_calendar` e responde "Todos os lançamentos do Mes".

**Quando acontece:** Sempre que o comando aparece na lista do Discord.

**Impacto:** Os membros esperam os lançamentos do dia.

**Sugestão:** Ajustar a descrição do comando.
