# `/arquivar_jogo` pode arquivar o jogo recém-remarcado
- Tipo: risco
- Gravidade: baixa
- Origem: issue #56, 28/12/2026
- Onde: `commands/quack_bet_aposta.py`, `arquivar_jogo`; `src/quack_bet/quack_banco.py`, `arquivar_jogo`

**O que acontece:** O comando espera a trava da rotina e só então busca o jogo, apenas pelo `partida_id`. No teste da issue #56, arquivou o jogo recadastrado (status 0), e não o antigo.

**Quando acontece:** Um mod arquiva um jogo adiado enquanto a rotina o apaga e recadastra com o mesmo `partida_id`.

**Impacto:** O jogo remarcado não é postado, e não há comando para desarquivar.

**Sugestão:** Ler o ID interno (`jogos.id`) antes de esperar a trava e recusar se ele mudou, como `registrar_manual` faz com o ID visto na confirmação. Relacionada: `arquivar-jogo-nao-tem-desfazer.md`.
