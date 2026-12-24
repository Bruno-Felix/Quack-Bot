# O agente guardião de dados usa nomes antigos de bancos
- Tipo: documentação
- Gravidade: média
- Origem: bancos em `data/`, 22/12/2026
- Onde: `.claude/agents/guardiao-dados.md`

**O que acontece:** O texto cita `quack_bet_br_2026.db`, `quack_tierlist.db` e `QUACK_BET_DB`, que mudaram, e diz que os status vão de 0 a 3, sem o 4 (Arquivado).

**Quando acontece:** Em toda execução da esteira que passa pelo guardião.

**Impacto:** Ele pode deixar de reconhecer um banco ou um status ao avaliar um plano.

**Sugestão:** Atualizar os nomes conforme `src/utils/bancos.py`. Como é parte da esteira, a mudança é feita fora da `/nova-feature`.
