# A virada para 2027 depende de trocar várias constantes à mão, na hora certa
- Tipo: risco
- Gravidade: alta
- Origem: times de 2027 e bancos por ano, 22/12/2026
- Onde: `src/utils/bancos.py`, `TEMPORADA_QUACK_BET` (ainda 2026) e `TEMPORADA_TIERLIST`; `src/site/rotas.py`, `TEMPORADAS_BRASILEIRAO`, `TEMPORADA_ANTERIOR` e `COMPETICOES`

**O que acontece:** A temporada atual está em lugares diferentes, sem nada que confira se eles combinam. Os textos do menu do site também são fixos, e `TEMPORADA_ANTERIOR` quebra se a lista tiver uma temporada só.

**Quando acontece:** Na virada de cada temporada. Para o Quack Bet, antes de catalogar o primeiro jogo de 2027.

**Impacto:** Se `TEMPORADA_QUACK_BET` não for trocada a tempo, os pontos de 2027 somam nos totais de 2026, porque os totais são acumulados.

**Sugestão:** No mínimo, uma checagem na inicialização que avise no log quando as constantes não combinarem. A longo prazo, um lugar só para a temporada.
