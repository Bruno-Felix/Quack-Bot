# Jogo com palpites que não fecham fica sem resultado e sem aviso
- Tipo: melhoria
- Gravidade: média
- Origem: issue #56, 28/12/2026
- Onde: `src/quack_bet/resultados.py`, `processar_resultados`; `src/quack_bet/quack_banco.py`, `_fechar_jogo`

**O que acontece:** `processar_resultados` lê só os jogos em status 2, então só eles recebem o aviso de "sem resultado" no canal. Um jogo preso em status 1 não é avisado, e `/registrar_resultado` o recusa.

**Quando acontece:** A mensagem do jogo é apagada ou não pode ser lida. `_fechar_jogo` imprime o erro, não grava nada e o jogo fica em status 1.

**Impacto:** Só o log mostra o problema. Ninguém pontua, e a projeção fica sem o placar do jogo até alguém arquivá-lo.

**Sugestão:** Um aviso próprio para status 1 passadas 2h30 do início, orientando o `/arquivar_jogo`. Relacionada: `jogo-sem-mensagem-gera-erro-a-cada-ciclo.md`, sobre o mesmo ponto do fechamento.
