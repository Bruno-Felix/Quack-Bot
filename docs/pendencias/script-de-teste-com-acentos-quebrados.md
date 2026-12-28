# O script de teste mostra acentos quebrados no Windows
- Tipo: documentação
- Gravidade: baixa
- Origem: issue #48, 27/12/2026
- Onde: `docs/como_testar.md`, função `testar_em_copia`

**O que acontece:** A linha "Cópia:" sai com o acento quebrado. O script define `PYTHONUTF8=1` só para o processo filho.

**Quando acontece:** Ao rodar o script no Windows com a saída redirecionada.

**Impacto:** Só a leitura do log de quem testa.

**Sugestão:** Documentar a execução com `PYTHONUTF8=1` ou reconfigurar a saída no início do script.
