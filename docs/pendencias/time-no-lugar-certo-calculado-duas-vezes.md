# A regra "time no lugar certo" é calculada duas vezes na projeção
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/consultas_projecao.py`, `situacao_do_time` (chamada em `_montar_times`) e `marcar_no_tier`

**O que acontece:** As duas comparam o tier do servidor, da última tierlist fechada, com o tier da posição atual na tabela, cada uma com a sua chamada a `tiers_da_tabela`. `_montar_times` (issue #50) gera `situacao`, usada no resumo da página do time e na API (o modal não a mostra). `marcar_no_tier` (issue #51) gera `no_tier` e `acertos_servidor`, usados na tabela e no placar da projeção.

**Quando acontece:** Em toda consulta da projeção com tierlist fechada, a partir de 2027 (`PRIMEIRA_TEMPORADA_VOTOS`). Antes disso só `situacao` é calculada. Pela leitura do código, hoje os resultados coincidem.

**Impacto:** Quem mudar a regra em um lugar e esquecer o outro deixa a tabela da projeção e a página do time discordando, e `no_tier` e `situacao` contraditórios na API.

**Sugestão:** Calcular uma vez e derivar `no_tier` da situação "certo", mantendo as marcas só a partir de 2027.
