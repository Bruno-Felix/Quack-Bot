# O card da tierlist mostra "Votação da rodada None" se a rodada não estiver gravada
- Tipo: risco
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/templates/projecao.html`, nota no topo do card "Tierlist do servidor"

**O que acontece:** O card usa `T.rodada_referencia` sem verificar se há valor. O modal e o resumo da página do time tratam o caso (macro `linha_votacao`, em `_votos_time.html`) e mostram só "Votação".

**Quando acontece:** Se a última votação fechada tiver `rodada_referencia` nula. Pela leitura do código, o fluxo atual não grava isso: o `/tierlist_abrir` usa a rodada informada ou `get_rodada_atual`, que sempre devolve um número. Seria preciso um registro gravado por outro caminho.

**Impacto:** Só visual: o card mostraria "rodada None", diferente do modal da mesma votação.

**Sugestão:** Usar no card a macro `linha_votacao`, mantendo a data de fechamento.
