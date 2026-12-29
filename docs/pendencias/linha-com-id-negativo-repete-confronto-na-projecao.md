# Linha com ID negativo pode deixar o confronto repetido na projeção
- Tipo: risco
- Gravidade: baixa
- Origem: issue #56, 28/12/2026
- Onde: `src/quack_tierlist/tierlist_banco.py`, `gravar_placar_do_registro`, `_id_livre` e `_linha_alvo`

**O que acontece:** Quando a projeção não tem o confronto e o `partida_id` dele está em outra linha, o registro do resultado cria a linha com um ID negativo (`_id_livre`). `_linha_alvo` procura a linha pelo `partida_id` da ESPN, então a sincronização seguinte grava uma segunda linha do confronto, sem placar.

**Quando acontece:** A projeção ainda não tem o confronto e o `partida_id` dele está em outro confronto sem placar. Exige que a ESPN reaproveite um ID, o que é raro.

**Impacto:** Os dois times ficam com um jogo a mais, e a projeção e a simulação saem infladas. Placar e pontos do Quack Bet não são afetados.

**Sugestão:** Em `_linha_alvo`, se o confronto já tiver uma linha de ID negativo, gravar nela, ou tratar junto de `jogos-duplicados-se-espn-trocar-id.md`, que propõe identificar a partida pelo confronto.
