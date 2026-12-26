# Método não permitido (405) continua em texto puro e em inglês
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #35, 25/12/2026
- Onde: `src/site/rotas.py`, `criar_app`

**O que acontece:** O site responde `405: Method Not Allowed`, sem a página de erro nem JSON.

**Quando acontece:** Em pedidos que não sejam `GET` ou `HEAD` a uma rota existente, como `POST /jogos`.

**Impacto:** Quase nenhum: o site só tem rotas `GET`, então só ferramentas e robôs chegam a essa resposta.

**Sugestão:** Tratar `HTTPMethodNotAllowed` no mesmo middleware do 404 (`tratar_rota_inexistente`), mantendo o cabeçalho `Allow`.
