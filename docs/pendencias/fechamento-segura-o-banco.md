# O fechamento de palpites segura o banco enquanto espera o Discord
- Tipo: risco
- Gravidade: baixa
- Origem: Quack Bet 2027 (issue #28), 25/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `_fechar_jogo`

**O que acontece:** A transação de escrita começa no primeiro palpite gravado e fica aberta enquanto o bot busca os demais usuários de cada reação no Discord. O comportamento é anterior à issue #28 (estava em `processar_palpites`).

**Quando acontece:** Na rotina das :00 ou :30, durante a leitura das reações. Desde a issue #56, `/registrar_resultado` e `/arquivar_jogo` esperam a trava da rotina, então não gravam mais nesse intervalo.

**Impacto:** Pela leitura do código, nenhum comando do bot grava no banco dos palpites fora da trava, então o erro "database is locked" que motivou a pendência não deve mais ocorrer por eles. Uma escrita de fora do bot nesse intervalo ainda falharia. Não foi reproduzido.

**Sugestão:** Ler todas as reações para uma lista e só depois abrir a conexão e gravar.
