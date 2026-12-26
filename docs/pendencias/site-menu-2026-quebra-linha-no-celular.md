# No celular, o menu do Brasileirão 26 quebra para uma segunda linha
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #35, 25/12/2026
- Onde: `src/site/templates/base.html`, `.topo` e `details.comp`

**O que acontece:** Em 390px, o seletor "Brasileirão 26" com o selo "encerrado" não cabe ao lado da marca e desce, deixando o header mais alto.

**Quando acontece:** Nas telas da temporada 2026. Foi visto nas páginas 404 e 429; as demais telas de 2026 usam o mesmo header de `base.html`, mas a quebra nelas não foi confirmada.

**Impacto:** Só estético, para quem acessa pelo celular.

**Sugestão:** Esconder o selo ou reduzir o espaçamento em telas estreitas.
