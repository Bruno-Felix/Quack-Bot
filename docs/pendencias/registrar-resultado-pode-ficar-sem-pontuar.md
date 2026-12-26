# Um jogo pode ficar finalizado sem que ninguém receba os pontos
- Tipo: bug
- Gravidade: média
- Origem: jogos arquivados, 11/12/2026; remoção de comandos sem uso (issue #41), 26/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `registrar_resultado` e `pontuar_usuarios`

**O que acontece:** O resultado e o status 3 são gravados e confirmados antes da pontuação, em outra conexão.

**Quando acontece:** Se a pontuação falhar depois disso, por exemplo com o banco travado ou o bot reiniciado no meio.

**Impacto:** Ninguém pontua, e o comando não pode ser repetido, porque só aceita jogos com status 2. A correção seria manual, no banco.

**Sugestão:** Gravar o resultado e os pontos na mesma transação.
