# Se a ESPN trocar o ID de um jogo, o placar antigo da projeção não é corrigido
- Tipo: risco
- Gravidade: baixa
- Origem: issue #56, 28/12/2026
- Onde: `src/quack_tierlist/tierlist_banco.py`, `_placar_a_gravar`

**O que acontece:** O ID novo vira uma segunda linha do confronto. Como `_placar_a_gravar` não cria um segundo placar no mesmo confronto, a linha nova fica sem placar e a antiga mantém o dela.

**Quando acontece:** Um jogo em status 0 ou 4 (ou fora do Quack Bet) já tem placar na projeção, e a ESPN passa a publicá-lo com outro ID e outro placar.

**Impacto:** A projeção mostra o placar antigo e não há comando para corrigir: `/registrar_resultado` só aceita jogos em status 2.

**Sugestão:** Tratar junto de `jogos-duplicados-se-espn-trocar-id.md`, que propõe identificar a partida pelo confronto.
