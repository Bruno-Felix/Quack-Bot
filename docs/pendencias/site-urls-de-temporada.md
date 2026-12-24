# Algumas URLs de temporada do site dão 404 ou ficam duplicadas
- Tipo: bug
- Gravidade: baixa
- Origem: times de 2027, 22/12/2026
- Onde: `src/site/rotas.py`, `criar_app` e `get_temporada`

**O que acontece:** `/2026/`, com barra no final, dá 404. Já `/2027/...` mostra o mesmo conteúdo das páginas sem prefixo.

**Quando acontece:** Ao digitar ou compartilhar o endereço dessas formas.

**Impacto:** O link parece quebrado, ou a mesma página fica com dois endereços.

**Sugestão:** Redirecionar os dois casos para o endereço principal.
