# A página "Votos" não mostra o acerto do fim do ciclo
- Tipo: melhoria
- Gravidade: baixa
- Origem: #55, 29/12/2026
- Onde: `src/site/templates/votos.html`, placar da pessoa; `src/quack_tierlist/marcas.py`, `calcular_marcas`

**O que acontece:** a página compara o voto com a tabela atual e com a do fechamento da própria votação (ou com a tierlist do servidor). O Ranking da Tierlist compara com a tabela do fechamento da votação seguinte, que "Votos" não mostra.

**Quando acontece:** ao clicar num ciclo terminado do Ranking da Tierlist.

**Impacto:** a pessoa clica em 9/20 e pode encontrar outros números.

**Sugestão:** mostrar também o resultado do ciclo em "Votos". Por ora, o card "Como funciona" da página do ranking avisa que os números podem ser diferentes.
