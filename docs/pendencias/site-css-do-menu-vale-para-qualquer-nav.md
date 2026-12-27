# O CSS do menu do topo vale para qualquer `<nav>` do site
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #48, 27/12/2026
- Onde: `src/site/templates/base.html`, seletores `nav` e `nav a`

**O que acontece:** Os estilos do menu principal usam o elemento `nav` sem classe.

**Quando acontece:** Quando uma página usa outro `<nav>` no conteúdo. No celular, ele ganha margem negativa e borda do menu do topo.

**Impacto:** Afeta quem for mexer no site; hoje nenhuma página é afetada (`votos.html` evita o `<nav>` por isso).

**Sugestão:** Limitar os seletores a `.topo nav`.
