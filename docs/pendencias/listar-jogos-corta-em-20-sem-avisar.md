# `/listar_jogos` mostra só os 20 primeiros jogos, sem avisar que há mais
- Tipo: melhoria
- Gravidade: baixa
- Origem: #46, 26/12/2026
- Onde: `commands/quack_bet_aposta.py`, `listar_jogos` (`for jogo in jogos[:20]`)

**O que acontece:** O comando lista os 20 jogos de data mais antiga do status e não informa que cortou o resto.

**Quando acontece:** Em qualquer status com mais de 20 jogos, como o status 0 com a temporada de 2027 catalogada (380 jogos).

**Impacto:** Quem opera o bot não encontra os jogos mais distantes e pode achar que não foram cadastrados.

**Sugestão:** Mostrar o total e paginar, ou aceitar um filtro por `partida_id` ou clube.
