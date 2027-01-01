# Quem reage em duas opções tem dois palpites no mesmo jogo
- Tipo: bug
- Gravidade: média
- Origem: lista de pendências do usuário, 24/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `processar_palpites` e `pontuar_usuarios`

**O que acontece:** No fechamento, cada reação vira um palpite. Nada confere se a pessoa já palpitou em outra opção do mesmo jogo, e nenhuma reação é removida.

**Quando acontece:** Quando alguém reage, por exemplo, em `1️⃣` e `2️⃣` e não tira uma delas antes do fechamento. Não há nenhum caso entre os 8.498 palpites de 2026 (cópia do banco de produção de 22/12/2026).

**Impacto:** A pessoa pontua se qualquer uma das opções acertar. Ela também conta duas vezes no total de palpites, o que pode mudar a faixa de pontos de todos.

**Sugestão:** Definir a regra (por exemplo, anular os palpites de quem marcou mais de uma opção e avisar) e aplicá-la no fechamento. Precisa de tratamento próprio: a troca das reações por botões, que também resolveria, foi descartada em 29/12/2026 (os palpites continuam sendo reações públicas).
