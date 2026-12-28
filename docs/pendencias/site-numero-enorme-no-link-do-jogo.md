# Um número enorme no link de um jogo causa erro interno no site
- Tipo: bug
- Gravidade: baixa
- Origem: issue #48, 27/12/2026
- Onde: `src/site/rotas.py`, `dados_jogo`, com `consultas.get_jogo`

**O que acontece:** `parse_int` aceita números de qualquer tamanho, e o SQLite recusa os maiores que 64 bits com `OverflowError`. Confirmado chamando `consultas.get_jogo(2026, 10**30)`.

**Quando acontece:** Ao abrir `/2026/jogo/` ou `/api/2026/jogo/` com um número de cerca de 20 dígitos ou mais. Em 2027, vale quando o banco do Quack Bet existir. `/copa/jogo/` usa a mesma conversão e não foi testado; pela leitura do código, `consultas_copa.get_jogo` compara o ID em Python, sem passá-lo ao SQLite quando o jogo não existe.

**Impacto:** A pessoa deve receber um erro 500 em texto puro (ver `site-500-em-texto-puro.md`), em vez de "Jogo não encontrado.". O bot continua funcionando.

**Sugestão:** Tratar como inexistente um ID fora do limite do SQLite, em `parse_int` ou antes da consulta.
