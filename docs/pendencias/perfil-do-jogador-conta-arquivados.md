# O perfil do jogador conta palpites de jogos arquivados
- Tipo: bug
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `src/site/consultas.py`, `get_jogador`

**O que acontece:** O perfil 1/E/2 e os times favoritos somam palpites de qualquer status, enquanto a taxa de acerto usa só jogos finalizados.

**Quando acontece:** Para quem palpitou em um jogo que depois foi arquivado.

**Impacto:** Os números da mesma página não batem entre si.

**Sugestão:** Decidir se palpites de jogos arquivados contam e usar o mesmo filtro nos dois.
