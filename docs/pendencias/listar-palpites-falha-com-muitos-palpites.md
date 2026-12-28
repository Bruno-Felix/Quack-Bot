# `/listar_palpites` falha em jogo com muitos palpites
- Tipo: bug
- Gravidade: baixa
- Origem: issue #60 (PR #61), 28/12/2026
- Onde: `commands/quack_bet_aposta.py`, `listar_palpites`

**O que acontece:** o comando junta o título e uma linha por palpite num texto único e o envia com `interaction.followup.send`, sem divisão nem corte.

**Quando acontece:** quando o texto passa de 2000 caracteres, o limite de uma mensagem do Discord. O dev-bot estima que isso ocorre com algumas dezenas de palpites; a falha não foi reproduzida.

**Impacto:** o envio falha e quem chamou o comando não recebe a lista.

**Sugestão:** paginar ou cortar com "e mais N".
