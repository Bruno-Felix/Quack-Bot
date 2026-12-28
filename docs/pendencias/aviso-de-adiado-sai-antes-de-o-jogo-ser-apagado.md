# Aviso de adiado sem data sai pouco antes de o jogo ser apagado
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #56, 28/12/2026
- Onde: `src/quack_bet/resultados.py`, `_motivo_sem_placar`; `commands/quack_bet_aposta.py`, `montar_embed_avisos`

**O que acontece:** O aviso "a ESPN adiou o jogo, sem nova data" usa o texto comum, que diz que o bot continua tentando e que um quack mod já pode usar `/registrar_resultado`. Na segunda detecção, 20 minutos ou mais depois, a regra de adiamento da sincronização apaga o jogo e os palpites.

**Quando acontece:** Um jogo em status 2 que a ESPN passa a mostrar como adiado, sem nova data, passadas 2h30 do horário original.

**Impacto:** O mod pode ler o aviso e já não encontrar o jogo.

**Sugestão:** Um texto próprio para esse motivo.
