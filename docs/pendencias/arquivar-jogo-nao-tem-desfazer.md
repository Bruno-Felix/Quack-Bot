# Um jogo arquivado por engano só volta editando o banco à mão
- Tipo: melhoria
- Gravidade: média
- Origem: jogos arquivados, 11/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `arquivar_jogo`

**O que acontece:** Não existe comando para desarquivar. O status anterior fica só no log e no embed de resposta. Foi uma decisão do plano original.

**Quando acontece:** Se alguém arquivar o jogo errado.

**Impacto:** O jogo fica sem resultado e sem pontos até uma correção manual em produção.

**Sugestão:** Um `/desarquivar_jogo`, restrito ao `quack mod`, que receba o status de destino.
