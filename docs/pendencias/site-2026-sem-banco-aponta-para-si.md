# Sem o banco de 2026, a página `/2026` manda o usuário para ela mesma
- Tipo: bug
- Gravidade: baixa
- Origem: times de 2027, 22/12/2026
- Onde: `src/site/rotas.py`, `ranking_sem_quack_bet` e `jogos_sem_quack_bet`

**O que acontece:** A página diz que o Quack Bet de 2026 "ainda não começou" e oferece um link para o ranking de 2026.

**Quando acontece:** Quando o arquivo do banco de 2026 não existe, como após um deploy incompleto.

**Impacto:** A mensagem é falsa e esconde o problema real.

**Sugestão:** Para temporadas encerradas, mostrar "dados indisponíveis", sem o link.
