# Jogo adiado pode mostrar o dia antigo como se ainda valesse
- Tipo: risco
- Gravidade: baixa
- Origem: #39, 26/12/2026
- Onde: `src/quack_bet/endpoints_get_jogos.py`, `get_lista_jogos` (ignora `STATUS_POSTPONED`)

**O que acontece:** a sincronização ignora eventos adiados, então o banco mantém a `partida_data` antiga. O jogo aparece como "dia antigo · horário a definir".

**Quando acontece:** quando a ESPN marca como adiado um jogo com status 0, até ela publicar a nova data.

**Impacto:** quem consulta `/proximos_jogos` ou `/jogo/{id}` pode achar que só falta o horário, quando o dia também mudou. Nenhum dado é alterado. Antes da #39, o jogo já aparecia com o dia e a hora antigos.

**Sugestão:** guardar em memória também os confrontos adiados e mostrar "data a definir" para eles.
