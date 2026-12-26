# Remover os comandos da Copa, menos o /ranking_copa
- Data: 2026-12-26 · Issue: #44 · Branch: Bruno-Felix/remover-os-comandos-da-copa-menos-o-ranking_copa
- Pedido: apagar `/postar_rodada_copa`, `/registrar_resultado_copa`, `/palpite_copa`, `/meus_palpites`, `/copa_meus_palpites` e `/ranking_acertos_apostas_copa`, com todo o código, agendamentos, carga inicial e JSONs que só serviam a eles. Mantém `/ranking_copa`, as páginas da Copa no site e o banco como está. Texto completo na issue.
- Rota: bot e site, sem design: `dev-bot` → `git rm` dos JSONs → `dev-site` → `guardiao-dados`, `analista-qualidade` e `testador` → `documentador` → `revisor` → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta; #41 já mergeada (PR #43); árvore limpa; plugins iguais à tabela |
| Entrevista | concluída | Uma rodada, sem perguntas; usuário confirmou tudo que foi assumido |
| Planejador | concluída | Plano proposto; áreas: bot, site (sem design) e docs |
| Guardião de dados (plano) | concluída | LIBERADO COM CONDIÇÕES (backup e conferência antes do deploy) |
| ⛔ Aprovação do plano | concluída | Aprovado pelo usuário, com a análise de riscos simplificada (a Copa só fica exibida no site) |
| dev-bot | concluída | 1632 linhas removidas, nenhuma inserida |
| `git rm` dos JSONs (orquestrador) | concluída | Quatro arquivos apagados; `classificacao_grupos_copa.json` fica |
| dev-site | concluída | Só a docstring de `get_ranking_aposta_grupos` |
| Guardião de dados (diff) | concluída | LIBERADO; hashes dos cinco bancos iguais |
| Analista de qualidade | concluída | 0 sugestões |
| Testador | concluída | PASSOU; nenhuma volta de correção |
| Documentador | concluída | 10 `.md` atualizados; duas pendências resolvidas apagadas com `git rm` |
| Revisor | concluída | APROVADO; dois ajustes de forma, já feitos |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/45 |
| Pendências | concluída | Uma documentada; duas já estavam em `docs/pendencias/` |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Pendência `copias-das-oitavas-podem-ser-postadas.md` | Apagar; as 6 cópias continuam no banco, escondidas no site | usuário |
| `registrar-resultado-pode-ficar-sem-pontuar.md`, `codigo-sem-uso.md`, `palpite-duplo-no-mesmo-jogo.md` | Tirar só as partes da Copa | usuário (confirmou) |
| Pendências citadas na issue | Apagar a dos 12 classificados; ajustar `comandos-admin-sem-permissao.md` e `banco-ausente-e-recriado-em-silencio.md` | usuário (confirmou) |
| `setup_quack_bet_copa_database` | Fica como está; banco novo nasce vazio | usuário (confirmou) |
| Perda do banco da Copa | Só um backup recupera; JSONs ficam no histórico do git | usuário (confirmou) |
| `/ranking_copa` | Texto, paginação e ordem não mudam | usuário (confirmou) |
| Comandos removidos | Somem do Discord, sem aviso nem redirecionamento | usuário (confirmou) |
| Site | Só o comentário em `consultas_copa.py`; sem design | usuário (confirmou) |
| `ESPORTES_CHANNEL_ID` | Continua no `.env.example` | usuário (confirmou) |
| `quack_bet_copa.md` | Descreve o que resta; mantém schema e regra das apostas | usuário (confirmou) |
| Busca por referências | Ignora `.claude/esteira/execucoes/` | usuário (confirmou) |
| Produção | Usuário confere jogo da Copa com status 1 ou 2 antes do deploy; se houver, o deploy espera | usuário (confirmou) |

## Plano aprovado
**Situação: aprovado pelo usuário em 2026-12-26.** Riscos revistos com ele: a Copa não será mais mexida e só fica exibida no site. A conferência de jogos com status 1 ou 2 foi dispensada, e sobra para o usuário guardar uma cópia de `quack_bet_2026_copa.db`.

**Áreas:** bot, site (só uma docstring, sem design) e docs.

### Bot (dev-bot)
| Arquivo | Mudança |
|---|---|
| `commands/quack_bet_copa.py` | Remover os itens da lista A |
| `src/quack_bet_copa/quack_copa_banco.py` | Remover os itens da lista B |
| `src/quack_bet_copa/palpite_views.py` | Apagar o arquivo inteiro |
| `src/schedule.py` | Remover `quack_bet_copa_cog` e os dois agendamentos de `fechar_palpites_copa` (`:00` e `:30`). Os outros seis agendamentos não mudam |

**A. `commands/quack_bet_copa.py`**
- Saem os comandos (método): `/postar_rodada_copa` (`postar_rodada_copa`), `/registrar_resultado_copa` (`registrar_resultado_copa`), `/palpite_copa` (`palpite`), `/meus_palpites` (`meus_palpites`), `/copa_meus_palpites` (`copa_meus_palpites`), `/ranking_acertos_apostas_copa` (`ranking_acertos_apostas_copa`).
- Saem também: o método `fechar_palpites_copa`; a classe `RankingAcertosApostasCopaView`; no `__init__`, as chamadas a `popular_selecoes_copa` e `popular_jogos_copa`; a constante `ESPORTES_CHANNEL_ID`; os imports `os`, `get_sort_triples_color`, `PalpiteView` e `construir_embed_palpite`.
- Ficam sem alteração: `RankingCopaView`, `/ranking_copa`, `setup`; a classe `QuackBetCopa` com `setup_quack_bet_copa_database()` no `__init__`; os imports `discord`, `commands`, `app_commands` e `quack_copa_banco`.

**B. `src/quack_bet_copa/quack_copa_banco.py`**
- Saem as funções:
  - Carga: `popular_selecoes_copa`, `popular_jogos_copa`
  - Postagem, fechamento e resultado: `postar_rodada_copa`, `atualizar_message_id`, `processar_palpites_copa`, `registrar_resultado_copa`, `pontuar_usuarios_copa`, `get_selecao_por_id`
  - Palpites e apostas: `get_meus_palpites`, `get_selecoes_para_palpite`, `get_aposta_copa`, `validar_aposta_copa`, `salvar_categoria_aposta_copa`, `finalizar_aposta_copa`, `prazo_palpite_copa_expirado`, `prazo_palpite_copa_formatado`, `_agora_iso`, `_dump_lista_json`
  - Ranking de acertos: `get_ranking_acertos_apostas_copa`, `_carregar_classificacao_grupos_copa`, `_parse_lista_json`
  - Já sem uso: `buscar_selecoes`, `get_todos_jogos`
- Saem as constantes: `ESPORTES_CHANNEL_ID`, `PRAZO_PALPITE_COPA`, `APOSTA_COPA_LIMITE` e `emoji_para_palpite`.
- Saem os imports: `os`, `json`, `datetime`, `discord`, `ZoneInfo` e `Path`.
- Ficam sem alteração: `get_db_copa_connection`, `setup_quack_bet_copa_database`, `get_ranking_copa` e os imports `sqlite3` e `bancos`.

### Arquivos estáticos (orquestrador, com `git rm`, depois do dev-bot)
Apagar de `static/quack_bet/`: `selecoes_copa.json`, `jogos_grupos.json`, `jogos_playoffs.json` e `jogos_template.json`. `classificacao_grupos_copa.json` fica.

### Site (dev-site)
`src/site/consultas_copa.py`: só a docstring de `get_ranking_aposta_grupos`. Trocar "Mesma regra de `quack_copa_banco.get_ranking_acertos_apostas_copa`" pela descrição da regra: os acertos são as escolhas que aparecem em `primeiros_colocados`, `classificados` e `ultimos_colocados` do JSON.

### Docs (documentador)
| Arquivo | Mudança |
|---|---|
| `.claude/rules/quack_bet_copa.md` | Reescrever para o que resta: `/ranking_copa`, criação das tabelas, schema, significado dos status e das apostas e link para o site. No `paths:`, tirar `palpite_views.py`, os quatro JSONs, `schedule.py` e os dois `triples_colors`. Manter os pontos de atenção que ainda valem: pontuação real por fase, cópias das oitavas, ranking vazio, paginação aberta a todos e IDs das seleções ligados ao JSON de classificação |
| `.claude/rules/README.md` | No índice, deixar só `/ranking_copa` na linha da Copa. Em "Visão rápida", trocar "JSONs da Copa" pelo único que resta |
| `.claude/rules/arquitetura.md` | Tirar o job da Copa, a carga por JSON na tabela de `__init__`, "a Copa se repopula pelo JSON", "e da Copa" em `ESPORTES_CHANNEL_ID` e "postar rodadas" nos comandos de admin |
| `.claude/rules/site.md` | Descrever a regra das apostas sem citar a função removida. Ajustar os trechos sobre o "+3" do código atual, a recarga do JSON e o bot voltar a pontuar a Copa |
| `CLAUDE.md` | Dizer que a Copa está encerrada, só para consulta (`/ranking_copa` e site), e ajustar a linha de `static/` |
| `README.md` | Só conferir |
| `docs/pendencias/comandos-admin-sem-permissao.md` | Tirar `commands/quack_bet_copa.py` de "Onde" |
| `docs/pendencias/banco-ausente-e-recriado-em-silencio.md` | Trocar a repopulação pelo comportamento novo: a Copa fica com as tabelas vazias. Em "Onde", citar `get_db_copa_connection` |
| `docs/pendencias/registrar-resultado-pode-ficar-sem-pontuar.md` | Tirar as funções e o parágrafo da Copa. O problema do Brasileirão continua |
| `docs/pendencias/codigo-sem-uso.md` | Tirar a Copa do título, de "Onde" e do texto |
| `docs/pendencias/palpite-duplo-no-mesmo-jogo.md` | Tirar "A Copa usa reações do mesmo jeito" |
| `docs/pendencias/copa-exige-12-classificados-e-mostra-8.md` | Apagar (listar em "Pendências resolvidas"; o orquestrador faz o `git rm`) |
| `docs/pendencias/copias-das-oitavas-podem-ser-postadas.md` | Apagar, do mesmo modo |

### Banco de dados
Nenhuma alteração de dados nem de schema, sem migração nem recálculo. O bot continua lendo `usuarios` (`id`, `pontos`) pelo `/ranking_copa`. Saem as inserções em `selecoes`, `jogos`, `usuarios`, `palpites` e `apostas_copa` e as atualizações em `jogos`, `usuarios` e `apostas_copa`. Ao iniciar, só `CREATE TABLE IF NOT EXISTS` e a checagem da coluna `finalizada`. Um banco novo passa a ficar sem seleções e jogos.

### Comandos e tarefas agendadas
Saem os seis da lista A; fica `/ranking_copa`. `src/schedule.py` passa de oito para seis agendamentos (três do guess, dois do Quack Bet e o da tierlist).

### Como verificar
Preparação: duas cópias completas do projeto na pasta temporária, "antes" (commit `4ffce00`) e "depois" (com as mudanças), cada uma com sua cópia de `data/`. Conferir em `bancos.CAMINHO_COPA` que cada uma usa só os próprios arquivos. Rodar os scripts de dentro de cada cópia, sem importar `main.py`, sem token e sem `bot.run`, `login` ou `tree.sync`.

| Critério da issue | Verificação |
|---|---|
| Os seis comandos não aparecem | `commands.Bot` dentro de `async with bot`, carregar todos os Cogs e comparar `bot.tree.get_commands()`: a diferença entre "antes" e "depois" deve ser exatamente os seis |
| Cogs carregam e o agendador inicia | Carregar os 12 Cogs sem exceção, com `SITE_PORT` numa porta livre. Rodar `scheduler_tasks(bot)` por 1 ou 2 segundos com `schedule.run_pending` trocado por uma função vazia. Conferir seis agendamentos |
| `/ranking_copa` mostra os mesmos dados | Chamar o callback nas duas cópias com interação e `fetch_user` falsos. Comparar título, descrição e rodapé das três páginas (45 usuários) e testar ⬅️/➡️ |
| Páginas da Copa iguais | Subir `criar_app` das duas cópias com o mesmo bot falso e `SITE_LIMITE_POR_MINUTO=0`. Comparar status e HTML de `/copa`, `/copa?aba=grupos`, `/copa/jogos`, dos 104 jogos visíveis e dos 45 jogadores, além de `/api/copa/...`. Os jogos 105 a 110 continuam em 404 |
| Iniciar não altera o banco da Copa | Comparar `iterdump` e hash do arquivo antes e depois de carregar o Cog duas vezes. Num banco vazio, as cinco tabelas são criadas sem registros |
| Nenhuma referência aos itens removidos | Depois do `documentador`, `git grep` por todos os nomes das listas A e B, `palpite_views` e os quatro JSONs, ignorando `.claude/esteira/execucoes/`. `ESPORTES_CHANNEL_ID`, `emoji_para_palpite`, `atualizar_message_id` e os imports podem existir em outras features: neles, conferir só os arquivos da Copa |

Além disso, `py_compile` nos arquivos Python editados e busca de imports sem uso nos dois da Copa. No fim, conferir que os bancos de `data/` da worktree têm o mesmo hash do início.

### Riscos
- Jogo da Copa com status 1 ou 2 em produção não poderia mais ser encerrado pelo bot. O usuário confere antes do deploy.
- Se o banco da Copa se perder, o bot não recria seleções e jogos. É preciso ter backup antes do deploy.
- Apagar os JSONs antes de tirar as chamadas do `__init__` impede o Cog de carregar: o `git rm` vem depois do `dev-bot`, no mesmo PR.
- `get_ranking_copa` fica entre funções que saem e pode ser apagada por engano.
- Os seis comandos só somem quando o bot subir e sincronizar. Até lá, quem usar um deles pode ver um erro.

## Impacto nos dados
**Veredito (plano): LIBERADO COM CONDIÇÕES.** Só retira escritas do banco da Copa. Sem mudança de schema nem de dados. Rodar o setup duas vezes numa cópia deixou o arquivo idêntico.

- Cópia local: 104 jogos com status 3, 6 com status 0 (105 a 110), nenhum com 1 ou 2.
- Os JSONs apagados são iguais ao banco, mas os jogos 97 a 104 (quartas à final) nunca estiveram neles. Resultados, palpites, pontos e apostas só existem no banco.
- As 2 apostas não finalizadas ficam no banco, mas deixam de ser visíveis para os donos.

**Condições no desenvolvimento:** manter `get_db_copa_connection`, `setup_quack_bet_copa_database`, `get_ranking_copa` e `classificacao_grupos_copa.json` sem alteração; `git rm` dos JSONs só depois de tirar as chamadas do `__init__`; não tocar em registros do banco.

**Condições antes do deploy (usuário):**
1. Com o bot parado, fazer backup de `data/quack_bet/quack_bet_2026_copa.db` fora do servidor.
2. No backup, rodar `SELECT partida_id, status, message_id FROM jogos WHERE status IN (1, 2);`. Sem linhas, seguir. Com linhas, parar e decidir à parte, sem usar `/registrar_resultado_copa` (soma +3 em qualquer fase).
3. Enviar o código sem `data/` nem `*.db`.

## Design escolhido
Não se aplica: nenhuma tela muda.

## Qualidade (aplicadas / só listadas)
Aplicadas: nenhuma. Só listadas: nenhuma.

## Arquivos alterados
- `commands/quack_bet_copa.py`, `src/quack_bet_copa/quack_copa_banco.py`, `src/schedule.py` (só remoções)
- `src/quack_bet_copa/palpite_views.py` (apagado)
- `static/quack_bet/`: `selecoes_copa.json`, `jogos_grupos.json`, `jogos_playoffs.json`, `jogos_template.json` (apagados)
- `src/site/consultas_copa.py` (docstring)
- `CLAUDE.md` e, em `.claude/rules/`: `quack_bet_copa.md`, `README.md`, `arquitetura.md`, `site.md`
- Em `docs/pendencias/`, ajustadas: `comandos-admin-sem-permissao.md`, `banco-ausente-e-recriado-em-silencio.md`, `registrar-resultado-pode-ficar-sem-pontuar.md`, `codigo-sem-uso.md`, `palpite-duplo-no-mesmo-jogo.md`
- Em `docs/pendencias/`, apagadas: `copa-exige-12-classificados-e-mostra-8.md`, `copias-das-oitavas-podem-ser-postadas.md`

## Testes
Feitos em cópias temporárias, "antes" (`4ffce00`) e "depois":
- **Comandos:** 26 antes, 20 depois. Saíram exatamente os seis.
- **Cogs e agendador:** os 12 carregam; de 8 para 6 agendamentos, todos chamando a rotina certa.
- **`/ranking_copa`:** embeds idênticos nas 3 páginas (45 usuários), com os botões.
- **Site:** 391 rotas da Copa, 0 diferenças em status e corpo. Jogos 105 a 110 seguem em 404.
- **Banco da Copa:** arquivo e conteúdo idênticos após duas cargas do Cog. Banco inexistente: cinco tabelas vazias.
- **Referências no código:** nenhuma. Compilação e imports sem problema.

Não testado: Discord real (sincronização e `/ranking_copa` no cliente), banco de produção e rotinas com API externa.
## Revisão
APROVADO. Os seis critérios de aceitação foram atendidos, e nenhuma referência aos itens removidos sobrou no código ou nos `.md`.

## Fora do escopo
### O /ranking_copa mostra "Página 1/0" quando não há usuários
- Tipo: bug
- Gravidade: baixa
- Onde: `commands/quack_bet_copa.py`, `RankingCopaView.gerar_embed`

**O que acontece:** Com o ranking vazio, o embed sai sem descrição e com o rodapé "Página 1/0". Já consta nos "Pontos de atenção" de `quack_bet_copa.md`, mas não há pendência registrada.
**Quando acontece:** Só com a tabela `usuarios` da Copa vazia, por exemplo se o banco sumir e for recriado. A cópia local tem 45 usuários.
**Impacto:** Quem usar o comando nessa situação vê uma resposta confusa, sem explicação.
**Sugestão:** Responder com uma mensagem como "Nenhum jogador no ranking" quando a lista vier vazia.
- Etapa: planejador
- Destino: documentada em docs/pendencias/ranking-copa-vazio-mostra-pagina-1-de-0.md

### O README.md da raiz lista comandos que não existem
- Tipo: documentação
- Gravidade: baixa
- Onde: `README.md`, seção "Funcionalidades"

**O que acontece:** A seção cita `/hoje`, `/semana` e `!fifa`, que não existem em `commands/`. A lista também não menciona o Quack Bet, a tierlist, o site nem os aniversários.
**Quando acontece:** Ao ler o README.
**Impacto:** Quem chega ao repositório tem uma visão errada do que o bot faz.
**Sugestão:** Reescrever a seção a partir do índice de `.claude/rules/README.md`.
- Etapa: documentador
- Destino: já documentada em docs/pendencias/documentacao-desatualizada.md

### O agente guardiao-dados cita nomes antigos dos bancos
- Tipo: documentação
- Gravidade: baixa
- Onde: `.claude/agents/guardiao-dados.md`, linha 9

**O que acontece:** O texto cita `quack_bet_br_2026.db`, `quack_bet_copa.db` e `quack_tierlist.db`. Os nomes atuais seguem o padrão `quack_bet_{ano}_{competicao}`, em `data/quack_bet/`.
**Quando acontece:** Em toda execução do agente.
**Impacto:** O agente pode procurar um banco pelo nome errado.
**Sugestão:** Atualizar os nomes fora da esteira, com plano aprovado.
- Etapa: documentador
- Destino: já documentada em docs/pendencias/agente-guardiao-cita-bancos-antigos.md
