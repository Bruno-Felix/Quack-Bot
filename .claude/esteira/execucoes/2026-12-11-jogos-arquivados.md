# Jogos sem resultado arquivados (temporada 2026 encerrada)
- Data: 2026-12-11 · Branch: develop
- Pedido: atualmente temos um problema devido a jogos adiados que não puderam ter seus resultados dados pela equipe do bot. Os jogos e os resultados desse ano está fechado, não terá mais resultados para ser inserindos ou alterados. o que aconteceu, aconteceu.
  - No log do square cloude está mostrando "erro JOGO 34/346335 . 2026-02-25 20:30:00 - Flamengo x Mirassol" de bucar jogos. parar isso.
  - Criar um novo status para simbolizar o jogo como esquecido, arquivado, ou algo assim.
  - criar no site essa visualização simples de quantos jogos tiveram resultados e quais não tiveram

## Plano aprovado
> **APROVADO em 2026-12-11** (versão 1, sem ajustes), incluindo o arquivamento dos 4 jogos com palpites (203 a 206).

### Decisões já tomadas
- Nome do status 4: **Arquivado**.
- Permissão do `/arquivar_jogo`: só quem tem o **cargo quack mod** (`1445483604992987267`).
- Participação no ranking: jogos arquivados **excluídos dos dois lados** (palpites do jogador e total de jogos).

### Origem do erro do log
`print` em `quack_banco.processar_palpites` (`src/quack_bet/quack_banco.py:216`), seguido de "Erro ao buscar mensagem" (linha 223). A função roda às :00 e :30 para jogos com `status IN (0, 1)` e data passada. Ela não consegue buscar a mensagem (`message_id` inválido ou `None`), pula o jogo, que continua no mesmo status, e falha de novo no ciclo seguinte, sem fim.

### Jogos sem resultado (cópia local `quack_bet.db`, que precisa ser conferida em produção)
| Status | id interno | partida_id | Data | Palpites | Gera o erro? |
|---|---|---|---|---|---|
| 0 | 34, 35, 36 | 346335 (Flamengo x Mirassol), 346337, 346349 | 25/02 | 0 | sim (`message_id` inválido) |
| 0 | 301, 311, 341, 361 | 346529, 346470, 346365, 346280 | 16/10 a 24/11 | 0 | sim (sem `message_id`) |
| 2 | 203, 204, 205, 206 | 346282, 346283, 346286, 346290 | 29/07 | 25, 24, 25, 23 | não |

### Bot (dev-bot)
| Arquivo | Mudança |
|---|---|
| `src/quack_bet/quack_banco.py` | Constante `STATUS_ARQUIVADO = 4`. Função `arquivar_jogo(partida_id)`: `SELECT id, status, ... WHERE partida_id = ?`. Lança `ValueError` se o jogo não existir, se tiver status 3 ("já finalizado") ou status 4 ("já arquivado"). Grava com `UPDATE jogos SET status = 4 WHERE id = <id interno> AND status IN (0,1,2)` e confere `rowcount == 1` antes do `commit`. Não toca em `palpites`, `palpites_*`, `resultado` nem `usuarios`. Devolve o id interno, `partida_id`, data, clubes, status anterior e o nº de palpites. Também registra com `print` no log, para dar para desfazer. |
| `commands/quack_bet_aposta.py` | Comando novo `/arquivar_jogo partida_id`, restrito ao cargo quack mod (`1445483604992987267`). Segue o padrão do `/registrar_resultado` (`defer` e `ValueError` → `❌ Erro: ...`). O embed mostra o confronto, "Jogo arquivado sem resultado", o status anterior, "Palpites mantidos: N, ninguém pontuou" e `ID: {partida_id}`. O `/listar_jogos` passa a aceitar o status 4 (validação, `describe` e `status_map` com `4: "Arquivados"`). |

O `processar_palpites`, o `get_jogos_postagem` e o `registrar_resultado` não mudam: os filtros atuais já deixam o status 4 de fora, então **o erro do log para quando os 7 jogos de status 0 forem arquivados**.

### Site (dev-site)
| Arquivo | Mudança |
|---|---|
| `src/site/consultas.py` | `STATUS_NOMES` ganha `4: "Arquivado"`. No `get_ranking`, o numerador da participação passa a contar só palpites em jogos com `status IN (2,3)`, o mesmo critério do divisor. Função nova `get_resumo_resultados()` (em modo `mode=ro`): total de jogos, com resultado (3), arquivados (4), em andamento (0, 1, 2) e a lista dos arquivados. |
| `src/site/rotas.py` | `/jogos` e `/api/jogos` recebem o `resumo`, com cache próprio. O filtro de status da Copa fica limitado a 0–3, para "Arquivado" não aparecer em `/copa/jogos`. |
| `src/site/templates/jogos.html` | Card no topo com "X com resultado · Y sem resultado" e a lista dos arquivados (data, confronto com link para `/jogo/{partida_id}` e nº de palpites). |

Com o `STATUS_NOMES`, o nome "Arquivado" também passa a aparecer no filtro de `/jogos`, em `/jogo/{id}` e no histórico de `/jogador/{id}`. Antes do dev-site, o designer publica 3 opções do card para você escolher.

### Banco de dados
- **Schema:** nenhuma mudança. O status 4 é um valor novo na coluna INTEGER que já existe.
- **Escrita:** só pelo `/arquivar_jogo`, uma linha por vez. Não há migração automática.
- **Não muda:** `palpites` (os 97 continuam guardados), `resultado`, `usuarios.pontos` e `acertos`.
- **Reversível:** voltando o status anterior manualmente. Ele aparece na resposta do comando e no log.

### Condições do guardião (deploy, feitas por você)
1. Baixar um backup de `quack_bet_br_2026.db` antes do primeiro `/arquivar_jogo`.
2. Conferir em produção com `/listar_jogos` status 0 e status 2, e arquivar só o que aparecer lá e tiver data passada.

## Impacto nos dados
**Guardião (Momento 1): LIBERADO COM CONDIÇÕES.**
- `quack_bet_br_2026.db`, tabela `jogos`: `UPDATE status = 4`, um jogo por chamada, reversível. As condições de busca por `partida_id`, `rowcount == 1` e status anterior no log foram incorporadas ao plano.
- `palpites` e `usuarios`: nenhuma escrita. Os jogos 203 a 206 nunca pontuaram.
- O site passa a exibir a participação de outro jeito, excluindo os arquivados dos dois lados. Aceito pelo usuário. As leituras continuam com `mode=ro`.
- `quack_bet_copa.db`: só leitura, com o filtro de status limitado a 0–3.
- Autorização explícita do usuário para arquivar os 4 jogos com palpites (203 a 206): **CONCEDIDA** em 2026-12-11 ("aprovar tudo").
## Design escolhido
**Opção B, versão 3**: https://claude.ai/artifact/Hc3cmuC8brtaUNgtzz978K (versão `1797005002-732c`). Aprovado em 2026-12-11 depois de 2 rodadas de alteração.
- Subtítulo com os **totais da temporada**, que não mudam com o filtro: "N jogos na temporada · X com resultado · Y sem resultado".
- 3 `.metricas` no topo:
  - **Com resultado**, com a %;
  - **Em andamento**, com "aguardando resultado" ou "nenhum jogo aberto";
  - **Arquivados**, como `<a>` para `/jogos?status=4`, com "adiados, sem resultado". Com 0 arquivados, vira um `<div>` sem link.
- **Sem componente separado de jogos arquivados.** Eles aparecem só na tabela, como linhas comuns com o selo "Arquivado".
- **Filtros sem card próprio:** a primeira faixa dentro do card da tabela (`.filtros.barra-filtros`), com "Mostrando N jogos" à direita (lista filtrada).
- **CSS novo:**
  - `a.metrica:hover`
  - `.metrica .valor.ok`
  - `.barra-filtros`
  - `.mostrando`
- **Ajuste no plano por causa do design:** `get_resumo_resultados` só precisa das contagens. A lista de arquivados não aparece na página. O filtro `/jogos?status=4` **precisa** funcionar.
## Sugestões de qualidade (aceitas / recusadas)
Todas as 3 foram aceitas:
- **Q1** (baixa): recolocar o espaço em `TIMES_BR_JSON_PATH = Path(...)`. Foi um erro de digitação do dev-bot dentro do diff, encontrado pelo guardião na Etapa 6.
- **Q2** (média): o `/listar_jogos` passa a usar `quack_banco.STATUS_ARQUIVADO` em vez do literal 4.
- **Q3** (baixa): o embed do `/arquivar_jogo` passa a tratar clube ausente no JSON, usando o id como nome, porque nesse ponto o UPDATE já foi commitado.

Recusadas: nenhuma.
## Arquivos alterados
| Arquivo | Etapa | Mudança |
|---|---|---|
| src/quack_bet/quack_banco.py | dev-bot | `STATUS_ARQUIVADO = 4` e `arquivar_jogo(partida_id)` |
| commands/quack_bet_aposta.py | dev-bot | `/arquivar_jogo` (cargo quack mod, handler de erro, clube ausente tratado); `/listar_jogos` aceita `STATUS_ARQUIVADO` |
| src/site/consultas.py | dev-site | `STATUS_NOMES` 4, `STATUS_NOMES_COPA`, participação só com status 2/3, `get_resumo_resultados()` |
| src/site/consultas_copa.py | dev-site | Usa `STATUS_NOMES_COPA` |
| src/site/rotas.py | dev-site | `resumo` em `/jogos` e `/api/jogos`, filtro da Copa limitado a 0–3 |
| src/site/templates/jogos.html | dev-site | Subtítulo da temporada, 3 cards, barra de filtros dentro do card da tabela, CSS |

**Guardião (Momento 2): LIBERADO COM CONDIÇÕES.** Condições 1, 2 e 3 e a permissão estão implementadas, e não há outra escrita. Ficam as condições de deploy: backup e conferência em produção.

## Testes
**PASSOU: 20 de 20**, em cópias dos bancos no scratchpad (`teste_arquivados`).
- `arquivar_jogo` cobre status 0 e 2, os erros de "já arquivado", "já finalizado" e "inexistente", e não altera palpites nem usuarios.
- `registrar_resultado` recusa jogo arquivado.
- A consulta do `processar_palpites` não retorna mais os arquivados.
- No site:
  - `/jogos`, `?status=4` e `?clube` têm os totais corretos e o "Mostrando N".
  - `/api/jogos` devolve o `resumo`.
  - `/jogo/346282` e `/jogador` abrem.
  - Ranking: participação máxima de 99,5%, com `total_jogos` 369.
  - `/copa/jogos` não mostra "Arquivado".
  - O cenário sem arquivados também foi testado.
- O embed com clube ausente funciona.
- Capturas do Playwright (1280px e 390px) foram movidas para `scratchpad/teste_arquivados/playwright`.

**Não testado:** o comando no Discord (`has_role` e handler), o `processar_palpites` real e o banco de produção.
## Revisão
**APROVADO** pelo revisor: escopo, bugs, dados, regras do projeto, documentação e design ok.
- O erro do log para quando os 7 jogos de status 0 forem arquivados, porque o `processar_palpites` filtra `status IN (0, 1)`.
- Problemas menores encontrados:
  1. Numeração dos "Pontos de atenção" em `quack_bet_aposta.md`. **Corrigido** pelo documentador.
  2. Só o `ValueError` é tratado depois do `defer`, igual aos outros comandos. Fica registrado.
  3. O embed mostra o status anterior como número. Fica registrado.

## Fora do escopo
Consolidado, sem repetições e ordenado por gravidade.

| Etapa | Arquivo | Problema | Gravidade |
|---|---|---|---|
| 1, 10 | src/quack_bet/quack_banco.py (processar_palpites) | Jogo de status 0 ou 1 sem `message_id` válido e com data passada volta a dar erro a cada ciclo. O arquivamento resolve os jogos de hoje, não a causa, que pode voltar em 2027 | média |
| 1 | src/quack_bet/quack_banco.py (registrar_resultado) | Grava status 3 antes de pontuar, sem transação | média |
| 1, 4, 7 | commands/quack_bet_aposta.py | Comandos de admin (`registrar_resultado`, `catalogar_jogos`, `listar_*`) sem checagem de permissão. Só o `/arquivar_jogo` tem | média |
| 9 | src/quack_bet/quack_banco.py | Sem comando de desarquivar. O status anterior só fica no log e no embed (decisão do plano) | média |
| 1 | src/quack_bet/quack_banco.py (processar_palpites) | `int(None)` aparece no log como "erro ao buscar mensagem", uma mensagem enganosa | baixa |
| 1 | src/quack_bet/quack_banco.py | `from datetime import datetime` duplicado | baixa |
| 2 | src/quack_bet/quack_banco.py (corrigir_message_ids) | Função com UPDATE de `message_id` fixos no código, sem uso aparente | baixa |
| 2 | src/quack_bet/quack_banco.py (processar_palpites) | `INSERT INTO palpites` sem unicidade: reprocessar o mesmo jogo duplicaria linhas | baixa |
| 2 | src/site/consultas.py (get_jogador) | `perfil` e `times_favoritos` contam palpites de qualquer status, incluindo arquivados | baixa |
| 4, 7 | commands/quack_bet_aposta.py | Comandos antigos quebram com `None` quando o clube não está no `times_br.json`. O `/listar_jogos` mostra o `message_id` cru | baixa |
| 10 | commands/quack_bet_aposta.py | Nos comandos com `defer`, uma exceção que não seja `ValueError` deixa a interação sem resposta | baixa |
| 9 | commands/quack_bet.py (/proximos_jogos) | Não filtra status: um jogo arquivado com data futura aparece na lista | baixa |
| 3 | src/site/templates/jogos.html | `/jogos` sem paginação (~380 linhas). A tabela rola para o lado no celular | baixa |
| 3 | src/site/templates/copa_jogos.html | Filtros de `/copa/jogos` continuam num card próprio, diferente do novo `/jogos` | baixa |
| 1, 6 | raiz (bancos locais) | A cópia local antiga `quack_bet.db` convive com `quack_bet_br_2026.db`, e este foi modificado às 12:47 sem mudança nos dados. Confirmar que ninguém rodou o bot local com escrita | baixa |
| 8 | .claude/agents/testador.md (esteira) | O Playwright MCP grava capturas em `.playwright-mcp/` na raiz do projeto. O orquestrador moveu para o scratchpad; vale ajustar a esteira | baixa |

Resolvido dentro da execução: a seção "Jogos pendentes de 2026" do planejamento foi atualizada pelo documentador.
