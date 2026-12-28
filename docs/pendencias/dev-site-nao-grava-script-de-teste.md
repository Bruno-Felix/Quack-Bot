# O `dev-site` não consegue gravar um script de teste fora do projeto
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `.claude/agents/dev-site.md`, hook `restringir_escrita.py` no frontmatter

**O que acontece:** O hook do `dev-site` não usa `--fora-do-projeto`, então `Edit` e `Write` fora do projeto são bloqueados. Ele só vale para essas ferramentas: pelo terminal, um `mkdir` não foi barrado. A definição do agente pede só `py_compile` como verificação mínima e diz que o testador tem o roteiro que usa cópia dos bancos.

**Quando acontece:** Quando a tarefa passada ao `dev-site` pede teste numa cópia temporária, como aconteceu na issue #50.

**Impacto:** O agente entrega sem testar no navegador, e o limite vale de forma diferente entre `Write` e terminal.

**Sugestão:** Liberar a pasta temporária para o `dev-site` ou não pedir a ele o teste em cópia, deixando-o com o testador. É mudança na esteira, feita fora dela e com plano aprovado.
