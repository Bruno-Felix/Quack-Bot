# Erros internos (500) do site continuam em texto puro
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #35, 25/12/2026
- Onde: `src/site/rotas.py`, `criar_app` (middlewares)

**O que acontece:** Nenhum middleware trata exceções não previstas, então vale a resposta padrão do aiohttp, inclusive em `/api/...`. Isso vem da leitura do código; o 500 não foi provocado.

**Quando acontece:** Numa falha inesperada numa consulta ou na montagem de uma página.

**Impacto:** O visitante vê uma tela sem o visual do site, e quem usa a API não recebe JSON.

**Sugestão:** Se quiser padronizar, tratar o 500 com `resposta_erro`, registrando a exceção no log.
