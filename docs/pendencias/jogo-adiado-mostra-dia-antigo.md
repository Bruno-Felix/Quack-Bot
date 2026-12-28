# Jogo adiado pode mostrar o dia antigo como se ainda valesse
- Tipo: risco
- Gravidade: baixa
- Origem: #39, 26/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `catalogar_novos_jogos` (não altera jogo com status 0 sem nova data)

**O que acontece:** a sincronização não atualiza jogo com status 0 cujo evento está adiado, então o banco mantém a `partida_data` antiga. O jogo aparece como "dia antigo · horário a definir". Desde a #29, os jogos com status 1 ou 2 nessa situação são apagados.

**Quando acontece:** quando a ESPN marca como adiado um jogo com status 0, até ela publicar a nova data.

**Impacto:** quem consulta `/proximos_jogos` ou `/jogo/{id}` pode achar que só falta o horário, quando o dia também mudou. Nenhum dado é alterado. Antes da #39, o jogo já aparecia com o dia e a hora antigos.

**Sugestão:** `get_lista_jogos` já devolve os confrontos adiados; guardá-los em memória e mostrar "data a definir" para eles.
