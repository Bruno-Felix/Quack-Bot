# A página `/jogos` lista a temporada inteira de uma vez
- Tipo: melhoria
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `src/site/templates/jogos.html`; `src/site/consultas.py`, `listar_jogos`

**O que acontece:** Não há paginação: são cerca de 380 linhas. No celular, a tabela rola para o lado.

**Quando acontece:** Ao abrir a página. Desde a catalogação pela ESPN, a temporada inteira entra de uma vez, então isso vale desde o começo do ano.

**Impacto:** A navegação fica cansativa, principalmente no celular.

**Sugestão:** Paginar ou agrupar por data. Muda a aparência, então passa pelo designer.
