# As cores e a marca de tier estão duplicadas em dois templates
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/templates/_tierlist_estilo.html` e `projecao_clube.html`, `--tier1` a `--tier5` e `.marca-tier`

**O que acontece:** Os dois arquivos definem os mesmos valores. A página da projeção e a de votos usam o `_tierlist_estilo.html`; a página do time tem a própria cópia. O modal (`_votos_time.html`) usa as cores de quem o inclui.

**Quando acontece:** Ao mudar uma cor de tier ou a marca em só um dos arquivos.

**Impacto:** A tierlist e a página do time, com o modal, ficariam com aparências diferentes.

**Sugestão:** Deixar as cores e `.marca-tier` num arquivo comum aos dois templates.
