# Usar a página de erro do site em endereços inexistentes e no limite de acessos
- Data: 2026-12-25 · Issue: #35 · Branch: Bruno-Felix/usar-a-pagina-de-erro-do-site-em-enderecos-inexi
- Pedido: responder com `erro.html` (ou JSON `{"erro": ...}` em `/api/...`) às URLs sem rota (404) e ao limite de acessos (429, mantendo o `Retry-After` e sem consultar banco nem Discord). O título de `erro.html` passa a depender do erro. Jogo, jogador, time e temporada inexistentes continuam iguais. Fora da task: `/2026/` com barra no final, limite de acessos e visual da página de erro.
- Rota: site sem design (`guardiao-dados` → plano → `dev-site` → conferências → `documentador` → `revisor` → PR)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, branch da worktree limpa, plugins iguais à tabela |
| planejador | concluída | Área site, "sim (sem design)", sem perguntas |
| guardiao-dados (plano) | concluída | LIBERADO, sem condições |
| ⛔ Aprovação do plano | concluída | Aprovado pelo usuário, sem ajustes |
| dev-site | concluída | 3 arquivos alterados, sem desvio do plano |
| guardiao-dados (diff) | concluída | LIBERADO, sem condições |
| analista-qualidade | concluída | 0 sugestões |
| testador | concluída | PASSOU nos 10 itens |
| documentador | concluída | `site.md` atualizado; nenhuma pendência resolvida |
| revisor | concluída | APROVADO, com 1 ressalva menor de texto, corrigida |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/37 |
| Pendências | concluída | 4 documentadas, a pedido do usuário |

## Plano aprovado
Decisões:
- 404: título "Não encontrado", mensagem "Página não encontrada."; na API, `{"erro": "Endereço não encontrado."}`.
- 429: título "Muitos acessos", mensagem "Muitos acessos. Tente de novo em instantes.", na página e na API.
- `/2026/` continua 404, com a página de erro e o menu do Brasileirão 26. 405 continua em texto puro.

| Arquivo | Mudança |
|---|---|
| `src/site/rotas.py` | `pagina_erro(request, status, titulo, mensagem, contexto)` (nova): único ponto que renderiza `erro.html`. `nao_encontrado` mantém a assinatura e passa a chamá-la com 404 e "Não encontrado". |
| `src/site/rotas.py` | `contexto_da_url(request)` (nova): menu pelo primeiro trecho do caminho. `copa` → `COPA`; ano de `TEMPORADAS_BRASILEIRAO`, comparado como texto → `contexto_brasileirao(ano)`; o resto → temporada padrão. |
| `src/site/rotas.py` | `resposta_erro(request, status, titulo, mensagem, mensagem_api)`: JSON se o primeiro trecho for `api`; senão, `pagina_erro` com `contexto_da_url`. |
| `src/site/rotas.py` | Middleware `tratar_rota_inexistente`: captura só `web.HTTPNotFound` e devolve `resposta_erro` com 404. |
| `src/site/rotas.py` | `criar_app`: `middlewares=[criar_limitador(<função que monta o 429>), tratar_rota_inexistente]`, com o limitador primeiro. |
| `src/site/protecao.py` | `criar_limitador(resposta_limite, limite=LIMITE_POR_MINUTO)`: chama `resposta_limite(request)` ao passar do limite e acrescenta o `Retry-After`. Contagem e janela não mudam. |
| `src/site/templates/erro.html` | Bloco `titulo` passa a `{{ titulo }} · Quack Bet`. O corpo não muda. |
| `.claude/rules/site.md` | "Ícone da aba", "Limite por IP", parágrafo de `erro.html` e fim da seção da API. |

Verificação: `criar_app(bot_falso)` com `aiohttp.test_utils`, sem importar `main.py`; `SITE_LIMITE_POR_MINUTO=3` antes de importar `src.site` para o 429, e `0` nos demais. Conferir `/jogoss`, `/copa/projecao`, `/2026/jogoss`, `/2026/`, `/api/*` inexistentes, 429 em página e API com `Retry-After` e sem banco/Discord, páginas de erro atuais idênticas às da `develop`, `POST /jogos` 405, caminhos estranhos sem 500 e capturas em desktop e celular.

## Impacto nos dados
LIBERADO, sem condições: a página de erro só lê constantes, sem acesso a banco nem Discord (conferido no código e em simulação). O diff também foi LIBERADO: contagem e janela do limitador não mudaram.

## Design escolhido
Não se aplica (o visual não muda).

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão. Pyright sem erros nem avisos.

## Arquivos alterados
- `src/site/rotas.py`: `pagina_erro`, `primeiro_trecho`, `contexto_da_url`, `resposta_erro`, `limite_excedido` e o middleware `tratar_rota_inexistente`; `nao_encontrado` usa `pagina_erro`; `criar_app` registra o limitador e depois o middleware de 404.
- `src/site/protecao.py`: `criar_limitador` recebe a função que monta a resposta e acrescenta o `Retry-After`.
- `src/site/templates/erro.html`: o título da aba vem do contexto.
- `.claude/rules/site.md`: seção "Páginas de erro", limite por IP, ícone da aba, API e ponto de atenção 14.

## Testes
PASSOU, sobre cópias de `src/` e `data/` fora do projeto:
- 404 em `/jogoss`, `/copa/projecao`, `/2026/jogoss` e `/2026/`, com título, menu e "Voltar" certos; JSON em `/api/...`.
- 429 em páginas e API, com `Retry-After`; URLs inexistentes contam no limite; resposta igual com `sqlite3.connect` e `bot.guilds` lançando erro.
- 32 URLs de erro comparadas com a `develop`: 31 idênticas; só `/api/2025`, sem rota, passou de texto puro para JSON, como previsto.
- `POST` continua 405, páginas normais continuam 200 e caminhos estranhos não dão 500.
- Capturas em 1280px e 390px, com o visual da página de erro que já existia.

Não testado: produção atrás do proxy da Square Cloud, tema claro, ícone visível na aba (só o `link` no HTML) e liberação depois da janela de 60 segundos.

## Revisão
APROVADO. Ressalva menor em `site.md` ("Na tabela abaixo" → "Na tabela acima"), corrigida pelo `documentador`.

## Fora do escopo
### Método não permitido (405) continua em texto puro e em inglês
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/rotas.py`, `criar_app`

**O que acontece:** O site responde `405: Method Not Allowed`, sem a página de erro nem JSON.
**Quando acontece:** Em pedidos que não sejam `GET` ou `HEAD` a uma rota existente, como `POST /jogos`.
**Impacto:** Quase nenhum: o site só tem rotas `GET`, então só ferramentas e robôs chegam a essa resposta.
**Sugestão:** Tratar `HTTPMethodNotAllowed` no mesmo middleware, mantendo o cabeçalho `Allow`.
- Etapa: planejador e guardiao-dados
- Destino: documentada em docs/pendencias/site-405-em-texto-puro.md

### Erros internos (500) continuam em texto puro
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/rotas.py`, `criar_app` (middlewares)

**O que acontece:** nenhum middleware trata exceções não previstas, então vale a resposta padrão do aiohttp, inclusive em `/api/...`. Isso vem da leitura do código; o 500 não foi provocado.
**Quando acontece:** uma falha inesperada numa consulta ou na montagem de uma página.
**Impacto:** o visitante vê uma tela sem o visual do site, e quem usa a API não recebe JSON.
**Sugestão:** se quiser padronizar, tratar o 500 com `resposta_erro`, registrando a exceção no log.
- Etapa: dev-site
- Destino: documentada em docs/pendencias/site-500-em-texto-puro.md

### O ano na URL aceita dígitos não latinos
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/rotas.py`, rotas `/{temporada:\d{4}}` e `get_temporada`

**O que acontece:** `/٢٠٢٦/jogos` (2026 em dígitos arábicos) responde 200 com a página de 2026. A `develop` faz o mesmo.
**Quando acontece:** Quando o ano é escrito com outros dígitos Unicode, que `\d` e `int()` aceitam.
**Impacto:** Praticamente nenhum. Só cria um endereço alternativo para a mesma página. Em URL inexistente, como `/٢٠٢٦/x`, o menu cai no Brasileirão 27.
**Sugestão:** Usar `[0-9]{4}` no padrão das rotas.
- Etapa: testador
- Destino: documentada em docs/pendencias/site-ano-aceita-digitos-nao-latinos.md

### No celular, o menu do Brasileirão 26 quebra para uma segunda linha
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/templates/base.html`, `.topo` e `details.comp`

**O que acontece:** Em 390px, o seletor "Brasileirão 26" com o selo "encerrado" não cabe ao lado da marca e desce, deixando o header mais alto.
**Quando acontece:** Nas telas da temporada 2026, vistas nas páginas 404 e 429. O header vem de `base.html`, que a mudança não altera.
**Impacto:** Só estético, para quem acessa pelo celular.
**Sugestão:** Esconder o selo ou reduzir o espaçamento em telas estreitas.
- Etapa: testador
- Destino: documentada em docs/pendencias/site-menu-2026-quebra-linha-no-celular.md
