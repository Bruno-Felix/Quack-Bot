# `/listar_jogos` mostra horário provisório como certo
- Tipo: melhoria
- Gravidade: baixa
- Origem: #39, 26/12/2026
- Onde: `commands/quack_bet_aposta.py`, `listar_jogos`

**O que acontece:** o comando mostra a data do banco sem dizer se a ESPN já confirmou o horário.

**Quando acontece:** em `/listar_jogos status: 0`, com os jogos de 2027 catalogados.

**Impacto:** o comando é aberto a todos, então alguém pode se programar para a hora errada.

**Sugestão:** usar `horario_confirmado` (`src/quack_bet/quack_banco.py`), a mesma função que `/proximos_jogos` e a página do jogo usam, com `formatar_data` (`src/utils/datas.py`).
