# O Quack Bet só conhece os clubes pelo ID do Cartola
- Tipo: bug
- Gravidade: média
- Origem: times de 2027, 22/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `get_clubes_br_por_id`; `src/site/consultas.py`, `montar_jogo`

**O que acontece:** O Quack Bet procura o clube em `times_br.json`, com os IDs do Cartola, sem considerar a temporada. Os clubes de 2027 usam IDs da ESPN, em outro arquivo.

**Quando acontece:** Quando os jogos de 2027 forem catalogados com IDs da ESPN.

**Impacto:** Os embeds do bot quebram e o site mostra "Clube 819" no lugar do nome.

**Sugestão:** Usar `get_clube(id, temporada)`, de `src/utils/clubes_br.py`, com a temporada do jogo. Fazer junto com a catalogação pela ESPN.
