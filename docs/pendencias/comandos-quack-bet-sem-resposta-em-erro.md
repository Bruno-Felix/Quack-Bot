# Comandos do Quack Bet ficam "pensando" quando ocorre um erro inesperado
- Tipo: bug
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `commands/quack_bet_aposta.py`, comandos com `defer()`

**O que acontece:** `/registrar_resultado` e `/arquivar_jogo` só tratam `ValueError`; `/catalogar_jogos` e os de listagem não tratam nenhum erro.

**Quando acontece:** Com a API fora do ar ou o banco travado, por exemplo.

**Impacto:** Quem usou o comando não recebe explicação, e o erro fica só no log.

**Sugestão:** Um tratamento de erro comum ao Cog, que responda e registre no log.
