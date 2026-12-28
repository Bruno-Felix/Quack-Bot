# Um time sem jogo cadastrado some da tierlist do site
- Tipo: risco
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/consultas_projecao.py`, `get_projecao`, filtro `com_jogos`

**O que acontece:** O card "Tierlist do servidor" só mostra os times que aparecem em `partidas`, mesmo que a tierlist gravada tenha todos. O empate é calculado com todos, então o modal de um time pode citar outro que não está no card. Com a tabela `partidas` vazia na temporada, a página inteira fica sem dados.

**Quando acontece:** Com votação fechada e o calendário incompleto no banco, a ponto de algum time não ter nenhum jogo. Num teste em cópia, com um só jogo cadastrado, apareceram 2 dos 20 times.

**Impacto:** A tierlist aparece incompleta e sem aviso. Deve ser raro, porque a sincronização baixa a temporada inteira da ESPN; não foi confirmado que ela sempre venha completa.

**Sugestão:** Montar os times do card a partir da tierlist gravada, não dos jogos.
