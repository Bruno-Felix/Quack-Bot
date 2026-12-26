# O fechamento de palpites segura o banco enquanto espera o Discord
- Tipo: risco
- Gravidade: baixa
- Origem: Quack Bet 2027 (issue #28), 25/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `_fechar_jogo`

**O que acontece:** A transação de escrita começa no primeiro palpite gravado e fica aberta enquanto o bot busca os demais usuários de cada reação no Discord. O comportamento é anterior à issue #28 (estava em `processar_palpites`).

**Quando acontece:** Se alguém usar `/registrar_resultado` ou `/arquivar_jogo` durante a leitura das reações, na rotina das :00 ou :30.

**Impacto:** Como o SQLite roda no loop do Discord, o bot pode travar por cerca de 5 segundos, e o comando falha com "database is locked", sem resposta no Discord. Nenhum dado é corrompido, e o comando pode ser repetido. O cenário vem da leitura do código e não foi reproduzido.

**Sugestão:** Ler todas as reações para uma lista e só depois abrir a conexão e gravar.
