# Consultas ao banco travam o bot enquanto rodam
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: botão Avançar da tierlist, 22/12/2026
- Onde: chamadas de banco nos comandos de `commands/quack_tierlist.py`, `commands/quack_bet.py` e `commands/quack_bet_aposta.py`

**O que acontece:** O SQLite roda direto no loop do Discord, que não atende mais nada nesse tempo. As consultas à ESPN (tierlist e Quack Bet, incluindo a sincronização do Quack Bet), o registro de resultado, o `/arquivar_jogo` e o site já usam outra thread. Outras chamadas HTTP com `requests` (calendário, imagens) continuam no loop.

**Quando acontece:** Com o banco travado ou uma API lenta.

**Impacto:** Comandos demoram ou expiram. Para o SQLite local, o efeito normalmente é imperceptível.

**Sugestão:** Começar pelas chamadas HTTP que restam, com `asyncio.to_thread`.
