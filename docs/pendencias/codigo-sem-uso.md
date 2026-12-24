# Há código e arquivos sem uso no Quack Bet e na tierlist
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: jogos arquivados e times de 2027, 11 e 22/12/2026
- Onde: `src/quack_bet/times.py`; `src/quack_tierlist/endpoints_partidas.py`; `src/quack_bet/quack_banco.py` (`corrigir_message_ids`, `import datetime` duplicado, `import discord`); `src/quack_bet/endpoints_get_jogos.py` (`request_clubes_e_prox_rodada`, `extrair_jogos`); `commands/quack_tierlist.py` (`clear_items()` redundante em `confirmar`)

**O que acontece:** Nada disso é chamado ou tem efeito.

**Quando acontece:** Ao ler ou alterar esses arquivos.

**Impacto:** Confunde quem mantém o código. `corrigir_message_ids` ainda altera dados fixos se alguém a chamar.

**Sugestão:** Remover numa task só de limpeza.
