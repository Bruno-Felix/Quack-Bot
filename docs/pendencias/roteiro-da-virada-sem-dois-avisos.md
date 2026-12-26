# O roteiro da virada não explica dois avisos do log
- Tipo: melhoria
- Gravidade: baixa
- Origem: Quack Bet 2027 (issue #28), 25/12/2026
- Onde: `docs/planejamento_brasileirao_2027.md`, "Depois de ligar", item 1

**O que acontece:** O item lista os avisos que o log não pode ter, mas não cita `[espn] AVISO` (confronto repetido) nem diz que `[postagem] AVISO` é esperado enquanto a ESPN não confirmar os horários.

**Quando acontece:** Na conferência do log depois do deploy.

**Impacto:** Um aviso normal pode parecer erro, e um confronto repetido pode passar despercebido.

**Sugestão:** Acrescentar os dois avisos ao item. O `[postagem] AVISO` só aparece para jogos dentro do prazo de postagem (5 dias).
