# Um jogo cancelado na ESPN ainda poderia ser postado
- Tipo: risco
- Gravidade: baixa
- Origem: Quack Bet 2027 (issue #28), 25/12/2026
- Onde: `src/quack_bet/endpoints_get_jogos.py`, `get_lista_jogos`; `src/quack_bet/quack_banco.py`, `get_jogos_postagem`

**O que acontece:** A sincronização só ignora eventos `STATUS_POSTPONED`. O campo `iniciado` não é usado na postagem, que olha o status 0 no banco, a data e o horário confirmado.

**Quando acontece:** Se a ESPN marcar um jogo como cancelado mantendo o horário confirmado e a data nos próximos 5 dias. O caso não foi visto nos dados, e não foi confirmado como a ESPN representa um cancelamento.

**Impacto:** O bot postaria um jogo que não vai acontecer.

**Sugestão:** Não tratar como confirmado um jogo já iniciado, encerrado ou cancelado.
