# Os testes do site deixam capturas dentro do projeto
- Tipo: melhoria
- Gravidade: baixa
- Origem: jogos arquivados e times de 2027, 11 e 22/12/2026
- Onde: `.claude/agents/testador.md`; pasta `.playwright-mcp/`, na raiz

**O que acontece:** O Playwright grava capturas e logs em `.playwright-mcp/`, embora o testador deva deixar tudo fora do projeto.

**Quando acontece:** Quando o testador abre as telas do site.

**Impacto:** Acumula arquivos locais. Eles não aparecem no `git status`.

**Sugestão:** Orientar o testador a gravar fora do projeto ou limpar a pasta no fim. Como é parte da esteira, a mudança é feita fora da `/nova-feature`.
