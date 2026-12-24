# A catalogação de jogos de 2027 depende da API do Cartola, que está encerrada
- Tipo: bug
- Gravidade: alta
- Origem: bancos por ano e times de 2027, 22/12/2026
- Onde: `src/quack_bet/endpoints_get_jogos.py`, `get_lista_jogos`; `src/quack_bet/quack_banco.py`, `catalogar_novos_jogos` e `get_jogos_postagem`

**O que acontece:** O Quack Bet busca os jogos só na API do Cartola. A tierlist já usa a ESPN, mas o Quack Bet não. Além do `/catalogar_jogos`, a rotina `postar_jogos` consulta o Cartola a cada hora.

**Quando acontece:** Ao catalogar qualquer jogo de 2027, pelo comando ou pela rotina automática.

**Impacto:** Sem jogos catalogados, não há palpites em 2027. O campeonato começa em 27/01/2027, segundo os jogos sincronizados pela tierlist.

**Sugestão:** Catalogar pela ESPN, reaproveitando `src/quack_tierlist/endpoints_espn.py`. Precisa ser feito junto com os clubes de 2027 (`quack-bet-nao-conhece-clubes-de-2027.md`) e a virada (`virada-de-temporada-manual.md`).
