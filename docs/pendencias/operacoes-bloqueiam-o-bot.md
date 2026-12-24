# Consultas ao banco e chamadas HTTP travam o bot enquanto rodam
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: botão Avançar da tierlist, 22/12/2026
- Onde: `src/quack_bet/quack_banco.py` (`catalogar_novos_jogos`) e chamadas de banco nos comandos de `commands/quack_tierlist.py`

**O que acontece:** A consulta ao Cartola e o SQLite rodam direto no loop do Discord, que não atende mais nada nesse tempo. A sincronização da ESPN e o site já usam outra thread.

**Quando acontece:** Principalmente com a API lenta: a consulta ao Cartola pode esperar até 10 segundos.

**Impacto:** Comandos demoram ou expiram. Para o SQLite local, o efeito normalmente é imperceptível.

**Sugestão:** Começar só pelas chamadas HTTP, com `asyncio.to_thread`.
