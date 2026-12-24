# `/proximos_jogos` mostra jogos arquivados com data futura
- Tipo: bug
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `get_proximos_jogos`

**O que acontece:** A consulta filtra só pela data, sem olhar o status.

**Quando acontece:** Quando um jogo é arquivado antes da data prevista.

**Impacto:** O jogo aparece como próximo, mas não receberá palpites.

**Sugestão:** Excluir o status 4 da consulta.
