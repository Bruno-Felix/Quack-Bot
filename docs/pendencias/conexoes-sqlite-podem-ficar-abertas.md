# Um erro no meio de uma consulta pode deixar a conexão aberta
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: times de 2027, 22/12/2026
- Onde: `src/quack_bet/quack_banco.py` (`atualizar_message_id` e outras) e `src/quack_tierlist/tierlist_banco.py`

**O que acontece:** Na maioria das funções, a conexão só é fechada se tudo der certo, sem `try/finally`.

**Quando acontece:** Quando uma consulta ou gravação falha.

**Impacto:** A conexão pode segurar o banco por um tempo e provocar outros erros de banco travado.

**Sugestão:** Um gerenciador de contexto único para abrir e fechar conexões, aplicado aos poucos.
