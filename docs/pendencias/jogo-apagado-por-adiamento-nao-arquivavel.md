# Jogo apagado por adiamento e nunca remarcado não pode ser arquivado
- Tipo: risco
- Gravidade: baixa
- Origem: #55, 29/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `_apagar_jogo` e `arquivar_jogo`

**O que acontece:** a sincronização apaga o jogo e os palpites, e só recadastra o jogo quando há nova data. O `/arquivar_jogo` só encontra jogos cadastrados.

**Quando acontece:** se um jogo já postado for adiado sem data e nunca for remarcado. Visto no código, sem reproduzir.

**Impacto:** o jogo some do Quack Bet sem registro de como terminou (a cópia fica só no `.jsonl`), e a temporada fica com menos de 380 jogos na página Jogos. O Ranking da Tierlist aceita até 10 confrontos fora do Quack Bet para encerrar; acima disso, não encerra.

**Sugestão:** permitir registrar esse confronto como arquivado, ou recadastrá-lo já arquivado.
