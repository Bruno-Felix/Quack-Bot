# Se o arquivo de um banco sumir, o bot cria outro e segue funcionando
- Tipo: risco
- Gravidade: média
- Origem: bancos em `data/`, 22/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `get_db_connection`; `src/quack_bet_copa/quack_copa_banco.py`, `popular_selecoes_copa` e `popular_jogos_copa`

**O que acontece:** O SQLite cria um arquivo vazio quando ele não existe. A Copa ainda é repopulada pelo JSON, com IDs que podem não bater com os de produção. O aviso da inicialização só reconhece bancos com nome ou local antigo.

**Quando acontece:** Após um deploy sem os bancos ou com um arquivo no lugar errado.

**Impacto:** O ranking aparece zerado e novos dados vão para o banco errado, sem aviso claro.

**Sugestão:** Avisar com destaque no log quando um banco esperado não existir. Cuidado: na virada de temporada, criar um banco vazio é o comportamento desejado.
