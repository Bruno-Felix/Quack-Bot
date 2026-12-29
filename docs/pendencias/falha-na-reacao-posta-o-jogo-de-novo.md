# Falha ao adicionar reação deixa o jogo para ser postado de novo
- Tipo: risco
- Gravidade: baixa
- Origem: issue #56, 28/12/2026 (o comportamento é anterior a ela)
- Onde: `commands/quack_bet_aposta.py`, `postar_jogos`

**O que acontece:** Se `add_reaction` falhar depois do `channel.send`, a exceção vai para o log, a mensagem fica no canal e o jogo continua com status 0. A mensagem só é apagada quando `atualizar_message_id` devolve `False`, não quando ele ou as reações levantam erro.

**Quando acontece:** Erro do Discord ou falta de permissão para reagir.

**Impacto:** O ciclo de postagem seguinte publica o mesmo jogo de novo, e os membros podem reagir na mensagem que o bot não lê.

**Sugestão:** Apagar a mensagem também quando as reações ou a gravação falharem.
