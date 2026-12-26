# As instruções do testador não protegem os bancos do projeto
- Tipo: risco
- Gravidade: média
- Origem: remoção de comandos sem uso (issue #41), 26/12/2026
- Onde: `.claude/agents/testador.md`, "Roteiro", itens 1 a 3

**O que acontece:** O item 2 diz que os bancos são abertos pelo nome relativo ao diretório de trabalho e manda rodar os scripts no scratchpad, onde estão as cópias. Mas `src/utils/bancos.py` calcula os caminhos pela raiz do próprio código (`RAIZ_PROJETO`), e não pelo diretório de trabalho. O item 1 ainda manda importar os módulos alterados com a raiz do projeto no `PYTHONPATH`.

**Quando acontece:** Quando um teste importa os módulos da worktree e chama uma função que grava (ou carrega um Cog que grava na inicialização), mesmo rodando no scratchpad.

**Impacto:** O teste altera os bancos da pasta de onde o código foi importado. Na worktree são cópias; no projeto principal seriam os bancos locais originais. Na execução da issue #41, o problema foi contornado copiando o projeto inteiro para uma pasta temporária.

**Sugestão:** Mandar copiar o projeto inteiro, com `data/` e sem `.git` nem `.env`, para o scratchpad e conferir `bancos.RAIZ_PROJETO` antes do teste; ou redefinir os caminhos de `bancos` no script. A mudança é na esteira, então é feita fora da `/nova-feature`, com plano aprovado.
