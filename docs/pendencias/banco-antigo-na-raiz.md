# O banco antigo `quack_bet.db` continua na raiz do projeto local
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `quack_bet.db`, na raiz (ignorado pelo git)

**O que acontece:** O arquivo não é usado, mas tem um nome parecido com o do banco da temporada.

**Quando acontece:** Ao fazer backup, migração ou consulta manual.

**Impacto:** Alguém pode copiar ou consultar o banco errado.

**Sugestão:** Conferir se há cópia em `backup_bancos/` e só então apagar, com autorização.
