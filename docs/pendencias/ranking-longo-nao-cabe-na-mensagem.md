# Ranking de Acertos e Pontos muito longo não cabe na mensagem do Discord
- Tipo: risco
- Gravidade: baixa
- Origem: #55, 29/12/2026
- Onde: `commands/quack_bet.py`, `ranking_quack_bet`

**O que acontece:** em Acertos e Pontos, todos os jogadores vão numa única descrição de embed, que o Discord limita a 4096 caracteres. A opção Tierlist já corta a lista nesse limite (`LIMITE_DESCRICAO`) e mostra "e mais N".

**Quando acontece:** com cerca de 90 a 100 jogadores (estimativa pelo tamanho da linha, sem reproduzir).

**Impacto:** o envio falha e o comando fica sem resposta.

**Sugestão:** reaproveitar o corte da opção Tierlist ou paginar, como no `/ranking_copa`.
