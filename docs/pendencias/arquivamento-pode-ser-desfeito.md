# Postar ou fechar um jogo pode desfazer o arquivamento dele
- Tipo: bug
- Gravidade: baixa
- Origem: Quack Bet 2027 (issue #28), 25/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `atualizar_message_id` e `_fechar_jogo`

**O que acontece:** As duas funções gravam o status sem conferir o atual. `atualizar_message_id` grava `status = 1` filtrando só por `partida_id`, e `_fechar_jogo` grava `status = 2` filtrando só por `id`. O `/arquivar_jogo` não usa a trava da rotina (`trava_jogos`), então pode rodar no meio dela.

**Quando acontece:** Se um mod arquivar o jogo enquanto o bot envia a mensagem e as reações dele, ou depois que `processar_palpites` já o selecionou para fechar (inclusive durante a leitura das reações).

**Impacto:** O arquivamento é perdido. O jogo volta a ficar aberto (status 1) e pode receber palpites, ou fica com os palpites encerrados (status 2) e volta a aceitar resultado.

**Sugestão:** Acrescentar `AND status = 0` ao `UPDATE` da postagem, avisando no log se nenhuma linha mudar, e `AND status IN (0, 1)` ao do fechamento, desfazendo a transação se nenhuma linha mudar.
