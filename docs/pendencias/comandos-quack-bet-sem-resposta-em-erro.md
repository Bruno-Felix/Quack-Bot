# Comandos do Quack Bet ficam "pensando" quando ocorre um erro inesperado
- Tipo: bug
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `commands/quack_bet_aposta.py`, comandos com `defer()`

**O que acontece:** `/arquivar_jogo` só trata `ValueError`, e os de listagem não tratam nenhum erro. O `/catalogar_jogos` já responde com `❌` quando a sincronização falha, e o `/registrar_resultado` (desde a issue #56) quando a validação ou a gravação falham.

**Quando acontece:** Com o banco travado, por exemplo.

**Impacto:** Quem usou o comando não recebe explicação, e o erro fica só no log.

**Sugestão:** Um tratamento de erro comum ao Cog, que responda e registre no log.
