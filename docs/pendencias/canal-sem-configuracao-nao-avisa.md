# O bot não avisa ao iniciar se o canal está sem configuração
- Tipo: melhoria
- Gravidade: média
- Origem: Usar só QUACK_BOT_CHANNEL_ID (issue #57), 28/12/2026
- Onde: `commands/quack_bet_aposta.py`, `postar_jogos` e `fechar_palpites`; `commands/quack_tierlist.py`, `tierlist_abrir`

**O que acontece:** O bot inicia normalmente com a variável do canal (`QUACK_BOT_CHANNEL_ID`) ausente, inválida ou apontando para um canal inexistente. O Quack Bet só mostra erros genéricos no log, e a tierlist não mostra nada quando a variável está vazia ou o canal não existe.

**Quando acontece:** Em um deploy sem a variável ou com o valor errado.

**Impacto:** Jogos deixam de ser postados e fechados até alguém ler o log.

**Sugestão:** Conferir o canal ao iniciar e imprimir um aviso claro, no estilo de `[bancos] AVISO`. Um aviso que só confira se o canal existe não detecta um canal válido, mas errado: nesse caso, jogos já postados não fecham e os novos vão para o canal errado.
