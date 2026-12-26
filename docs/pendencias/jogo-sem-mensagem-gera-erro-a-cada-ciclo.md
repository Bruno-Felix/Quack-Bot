# Jogo vencido e nunca postado gera erro no log a cada 30 minutos
- Tipo: bug
- Gravidade: média
- Origem: jogos arquivados, 11/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `processar_palpites` e `_fechar_jogo`

**O que acontece:** A rotina tenta ler a mensagem de todo jogo vencido com status 0 ou 1, mesmo sem `message_id`. O erro aparece como "Erro ao buscar mensagem None", que não explica a causa.

**Quando acontece:** Às :00 e :30, enquanto existir um jogo vencido que nunca foi postado, por exemplo com o bot parado ou com o horário nunca confirmado pela ESPN (só jogos confirmados são postados).

**Impacto:** Polui o log e esconde erros reais. Arquivar resolve cada jogo, mas não impede novos casos.

**Sugestão:** Ignorar jogos sem `message_id`, com um aviso claro, ou propor o arquivamento.
