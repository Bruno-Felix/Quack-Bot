# Sem o banco do Quack Bet, a página inicial não leva ao Ranking da Tierlist
- Tipo: melhoria
- Gravidade: baixa
- Origem: #55, 29/12/2026
- Onde: `src/site/templates/ranking.html`, bloco `sem_quack_bet`

**O que acontece:** o estado vazio "O Quack Bet ainda não começou" não inclui o seletor do ranking, então não há link para `/?tipo=tierlist`, embora esse ranking funcione sem aquele banco.

**Quando acontece:** só se o arquivo do Quack Bet da temporada não existir ou estiver sem tabelas. O bot o cria ao iniciar, então é raro em produção. Visto só no código.

**Impacto:** quem entra pela página inicial não descobre o ranking. O link direto e o do Discord funcionam.

**Sugestão:** incluir `_seletor_ranking.html` também nesse estado.
