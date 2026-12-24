# Um deploy por zip pode sobrescrever os bancos de produção
- Tipo: risco
- Gravidade: alta
- Origem: bancos por ano, 22/12/2026
- Onde: raiz do projeto (não existe `.squarecloudignore`)

**O que acontece:** Nada impede que `data/`, `*.db` e `backup_bancos/` entrem no pacote enviado à Square Cloud. Hoje a proteção é só o roteiro manual de `.claude/rules/arquitetura.md`.

**Quando acontece:** Ao enviar o projeto inteiro em zip a partir da máquina local.

**Impacto:** Os bancos locais, antigos, substituiriam os de produção, com perda de palpites e pontos.

**Sugestão:** Criar um `.squarecloudignore` com `data/`, `*.db`, `backup_bancos/` e `.env`. Conferir na documentação da Square Cloud se ele vale para a forma de envio usada.
