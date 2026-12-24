# Comandos do Quack Bet quebram com um clube sem cadastro
- Tipo: bug
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `commands/quack_bet_aposta.py`, `registrar_resultado`, `postar_jogos`, `fechar_palpites` e `listar_jogos`; `src/quack_bet/quack_banco.py`, `processar_palpites`

**O que acontece:** O código lê o nome e o emoji do clube sem conferir se ele foi encontrado. Só o `/arquivar_jogo` trata esse caso.

**Quando acontece:** Quando um jogo tem um clube que não está em `times_br.json`.

**Impacto:** O comando fica sem resposta. Nas rotinas automáticas, um jogo com problema impede os seguintes. No `/registrar_resultado`, os pontos já foram gravados quando o erro acontece.

**Sugestão:** Uma função única que devolva nome e emoji com valores padrão.
