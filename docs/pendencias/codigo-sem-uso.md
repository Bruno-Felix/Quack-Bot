# Há código e arquivos sem uso no Quack Bet, na tierlist e em `mentions.py`
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: jogos arquivados e times de 2027, 11 e 22/12/2026; remoção de comandos sem uso (issue #41), 26/12/2026; Usar só QUACK_BOT_CHANNEL_ID (issue #57), 28/12/2026
- Onde: `src/quack_bet/times.py`; `src/quack_tierlist/endpoints_partidas.py`; `src/quack_bet/quack_banco.py` (`corrigir_message_ids`, `import discord`); `src/quack_bet/endpoints_get_jogos.py` (`request_clubes_e_prox_rodada`, `extrair_jogos`); `commands/quack_bet_aposta.py` (`fechar_palpites`, trechos comentados da thread); `commands/quack_tierlist.py` (`clear_items()` redundante em `confirmar`); `src/mentions.py` (`get_users_by_reaction`), importada em `commands/message.py`; `static/aniversarios.csv`

**O que acontece:** Nada disso é chamado ou tem efeito. A função de `mentions.py` só aparece na própria definição e no import de `message.py`, o `import discord` de `quack_banco.py` não é usado e o CSV está vazio (0 bytes) e não é citado pelo código. Isso já era assim antes da issue #41. Em `fechar_palpites`, dois trechos desativados citam a thread `1466162540244631776` e o envio do aviso para ela.

**Quando acontece:** Ao ler ou alterar esses arquivos.

**Impacto:** Confunde quem mantém o código. `corrigir_message_ids` ainda altera dados fixos se alguém a chamar. Os trechos da thread sugerem um segundo canal que não é usado, sem afetar o bot.

**Sugestão:** Remover numa task só de limpeza.
