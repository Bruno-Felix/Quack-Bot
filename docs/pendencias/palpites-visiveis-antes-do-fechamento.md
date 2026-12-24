# Os palpites ficam visíveis antes do fechamento
- Tipo: melhoria
- Gravidade: média
- Origem: lista de pendências do usuário, 24/12/2026
- Onde: `commands/quack_bet_aposta.py`, `postar_jogos`; `src/quack_bet/quack_banco.py`, `processar_palpites`; `src/site/` (jogos abertos). Proposta em `docs/planejamento_brasileirao_2027.md`, "Esconder os palpites até o fechamento"

**O que acontece:** Os palpites são reações públicas no Discord, e o site também mostra a contagem dos jogos abertos.

**Quando acontece:** Em todo jogo, da postagem até o fechamento. Reações feitas depois do início do jogo ainda contam até o próximo ciclo de :00 ou :30.

**Impacto:** Quem palpita por último pode escolher de propósito a opção menos votada, que vale mais pontos, ou palpitar com o jogo já em andamento.

**Sugestão:** Trocar as reações por botões, gravar o palpite na hora com confirmação privada, permitir a troca até o início do jogo e só mostrar a distribuição depois. Também resolve o palpite duplo (`palpite-duplo-no-mesmo-jogo.md`). É uma mudança grande, que exige botões que continuem funcionando após reiniciar o bot e uma análise do impacto no banco. O ideal é decidir antes de postar os jogos de 2027.
