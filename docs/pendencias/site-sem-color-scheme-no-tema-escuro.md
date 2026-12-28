# O site não declara `color-scheme` no tema escuro
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/templates/base.html`, bloco `prefers-color-scheme: dark`

**O que acontece:** As cores da página mudam, mas não há `color-scheme` declarado, e o navegador continua desenhando as barras de rolagem no estilo claro. No modal de um time aparece uma faixa clara ao lado da lista (visto no teste da issue #50).

**Quando acontece:** No tema escuro, com barra de rolagem visível (computador).

**Impacto:** Só visual.

**Sugestão:** Declarar `color-scheme: light dark` no `:root`.
