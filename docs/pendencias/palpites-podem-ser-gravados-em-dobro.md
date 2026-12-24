# O banco não impede palpites repetidos no mesmo jogo
- Tipo: risco
- Gravidade: baixa
- Origem: jogos arquivados, 11/12/2026
- Onde: `src/quack_bet/quack_banco.py`, tabela `palpites` e `processar_palpites`

**O que acontece:** Não existe restrição de unicidade por usuário, jogo e palpite. Só o status do jogo evita o reprocessamento.

**Quando acontece:** Se um jogo já fechado voltar para o status 0 ou 1, por correção manual por exemplo.

**Impacto:** Os palpites seriam contados e pontuados em dobro.

**Sugestão:** Apagar ou ignorar os palpites existentes antes de gravar. Uma restrição no banco exige avaliar os dados de produção.
