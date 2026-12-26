# Há código e arquivos sem uso no Quack Bet, na tierlist, na Copa e em `mentions.py`
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: jogos arquivados e times de 2027, 11 e 22/12/2026; remoção de comandos sem uso (issue #41), 26/12/2026
- Onde: `src/quack_bet/times.py`; `src/quack_tierlist/endpoints_partidas.py`; `src/quack_bet/quack_banco.py` (`corrigir_message_ids`, `import discord`); `src/quack_bet/endpoints_get_jogos.py` (`request_clubes_e_prox_rodada`, `extrair_jogos`); `commands/quack_tierlist.py` (`clear_items()` redundante em `confirmar`); `src/quack_bet_copa/quack_copa_banco.py` (`buscar_selecoes`, `get_todos_jogos`, `import discord`); `src/mentions.py` (`get_users_by_reaction`), importada em `commands/message.py`; `static/aniversarios.csv`

**O que acontece:** Nada disso é chamado ou tem efeito. Na Copa e em `mentions.py`, as funções só aparecem na própria definição (e, no caso de `get_users_by_reaction`, no import de `message.py`), o `import discord` não é usado e o CSV está vazio (0 bytes) e não é citado pelo código. Isso já era assim antes da issue #41.

**Quando acontece:** Ao ler ou alterar esses arquivos.

**Impacto:** Confunde quem mantém o código. `corrigir_message_ids` ainda altera dados fixos se alguém a chamar.

**Sugestão:** Remover numa task só de limpeza.
