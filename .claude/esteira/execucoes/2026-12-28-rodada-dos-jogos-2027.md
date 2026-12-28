# Gravar a rodada dos jogos de 2027 e mostrá-la no bot e no site
- Data: 2026-12-28 · Issue: #60 · Branch: Bruno-Felix/gravar-a-rodada-dos-jogos-de-2027-e-mostra-la-no
- Pedido: gravar a rodada dos 380 jogos de 2027 (coluna `rodada` em `jogos`, JSON com as rodadas da CBF e comando temporário `/sincronizar_rodadas`) e mostrá-la em todos os lugares do bot e do site que exibem jogos. Texto completo e JSON na issue.
- Rota: bot e site, sem design (`dev-bot` → `dev-site` → conferências → `documentador` → `revisor` → PR)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Execução nova, árvore limpa, plugins iguais à tabela |
| Plano (planejador) | concluída | Áreas: bot e site |
| ⛔ Entrevista | concluída | 1 rodada, respondida pelo usuário em 2026-12-28 |
| Guardião de dados (plano) | concluída | LIBERADO COM CONDIÇÕES (13) |
| ⛔ Plano e dados | concluída | Aprovado pelo usuário em 2026-12-28, com as 13 condições. Autorizadas as três mudanças de dados |
| Design | dispensada | Pedido do usuário: o mais simples, seguindo o visual que já existe |
| Desenvolvimento do bot (dev-bot) | concluída | 3 arquivos alterados e 4 novos. O `quack_banco.py` foi editado primeiro por script no terminal e o `ALTER TABLE` refeito com `Edit`; diff conferido pelo orquestrador, dentro do autorizado |
| Desenvolvimento do site (dev-site) | concluída | 5 arquivos alterados, sem CSS novo |
| Guardião de dados (diff) | concluída | LIBERADO; condições 1 a 8 atendidas, bancos da worktree intactos |
| Qualidade (analista-qualidade) | concluída | 4 sugestões, todas `aplicar` |
| Testes (testador) | concluída | PASSOU nos 10 critérios, sem falhas |
| Correções (volta 1 de 2) | concluída | Q1 a Q4 aplicadas |
| Reteste das correções | concluída | PASSOU: projeção de 2027, página do jogo e embed de palpites |
| Documentação (documentador) | concluída | 11 arquivos; nenhuma pendência resolvida |
| Revisão (revisor) | concluída | APROVADO; 4 ajustes menores de documentação aplicados |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/61 |
| Pendências | concluída | 2 documentadas; as outras 3 já estavam em `docs/pendencias/` |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Rodada nas mensagens do bot | No texto, abaixo do confronto: "Rodada 5 · 27/01/2027 17:00", ou só "Rodada 5" sem data. O formato de data de cada mensagem não muda | usuário |
| Tabelas do site (`/jogos` e histórico do jogador) | Coluna "Rod." só se algum jogo da lista tiver rodada; "-" em jogo sem rodada | usuário |
| Lista Assumido (abaixo) | Confirmada inteira | usuário |

**Assumido e confirmado**

- Coluna: o bot cria `rodada INTEGER` ao iniciar, só no banco de 2027 e só se não existir. Os jogos atuais ficam sem rodada até o comando.
- Jogo novo: a sincronização grava a rodada do JSON ao inserir. Confronto fora do JSON entra sem rodada, sem erro.
- Jogo existente: a sincronização nunca muda a rodada nem preenche uma vazia.
- Jogo adiado, apagado e recadastrado: volta com a mesma rodada, lida do JSON. A cópia em `.jsonl` também guarda a rodada.
- Comando: preenche vazias e corrige diferentes do JSON, em qualquer status.
- Resposta do comando: pública; lista de jogos sem rodada cortada com "e mais N" no limite do Discord.
- Mensagens postadas: edita as dos status 1 e 2; se falhar, a rotina tenta de novo. Avisos de encerramento já enviados não mudam.
- Isolamento: comando em arquivo próprio em `commands/`. JSON e leitura dele são permanentes.
- Jogo sem rodada no bot: mensagem sai como hoje.
- Mensagem de "Jogo adiado" também mostra a rodada.
- `/listar_palpites`: só a rodada no título, sem o nome dos times.
- Site com banco sem a coluna: funciona e trata o jogo como sem rodada; não busca no JSON o que falta no Quack Bet.
- Página do jogo: "data · Rodada 5 · ID".
- Página do time na projeção (2027): usa o JSON, inclusive nos jogos "a definir", e funciona antes do comando. Nada gravado no banco da tierlist; `/tierlist_abrir` não muda.
- Card "Maior zebra": rodada numa linha junto do confronto.
- API: `rodada` em `/api/jogos`, `/api/jogo` e `/api/jogador`, `null` quando não houver; na API da página do time o campo passa a vir preenchido. A da Copa não muda.
- Sem filtro, ordenação nem agrupamento por rodada.
## Plano aprovado
**Aprovado pelo usuário em 2026-12-28.** Áreas: bot e site. Precisa de site: sim.

### Bot (dev-bot)
| Arquivo | Mudança |
|---|---|
| `src/data/rodadas_br_2027.json` (novo) | Lista da issue, no mesmo formato: `"rodada": [[mandante, visitante], ...]` |
| `src/utils/rodadas_br.py` (novo, permanente) | `rodada_do_jogo(casa, visitante, temporada)`: lê o JSON com cache, compara os IDs como texto e devolve `None` se a temporada não tiver arquivo ou o confronto não estiver nele. Também uma função que junta "Rodada N" a um texto e o devolve intacto sem rodada |
| `src/quack_bet/quack_banco.py`, schema | `setup_quack_bet_database`: `rodada INTEGER` no `CREATE TABLE`; em banco existente, consulta `PRAGMA table_info(jogos)` e roda `ALTER TABLE jogos ADD COLUMN rodada INTEGER` só se faltar |
| `src/quack_bet/quack_banco.py`, inserção | `_inserir_jogo` grava a rodada do JSON (jogo novo e recadastrado por adiamento). `_atualizar_jogo` não muda |
| `src/quack_bet/quack_banco.py`, leitura | Incluir `rodada` em `_jogos_do_banco_por_confronto`, `processar_palpites`/`_fechar_jogo`, `registrar_resultado`, `arquivar_jogo`, `get_proximos_jogos`, `get_jogos_postagem`, `get_jogo` e `get_jogos_por_status` |
| `commands/quack_bet.py` | `/proximos_jogos`: "Rodada 5 · 27/01/2027 17:00", ou com "horário a definir" |
| `commands/quack_bet_aposta.py` | Rodada em `montar_embed_jogo`, `montar_embed_adiado`, aviso de encerramento, `/registrar_resultado`, `/arquivar_jogo` e `/listar_jogos`. Em `/listar_palpites`, rodada no título, via `get_jogo`, tolerando jogo inexistente |
| `src/quack_bet/sincronizar_rodadas.py` (novo, temporário) | Numa transação `BEGIN IMMEDIATE`, compara cada jogo com o JSON e faz `UPDATE jogos SET rodada = ? WHERE id = ?` só onde for diferente. Em erro, desfaz tudo. Devolve atualizados, já certos e sem rodada no JSON (estes não são alterados) |
| `commands/sincronizar_rodadas.py` (novo, temporário) | Cog próprio com `/sincronizar_rodadas`: checagem de cargo e recusa como no `/arquivar_jogo`; `defer`; `trava_jogos` do Cog `QuackBetApostas`; gravação em `asyncio.to_thread`. Depois põe os jogos atualizados com status 1 ou 2 e `message_id` em `embeds_pendentes`, chama `editar_embeds_pendentes` e responde com o resumo |

Remoção futura: apagar os dois arquivos temporários e a documentação deles. Nenhum outro arquivo os importa.

### Site (dev-site)
| Arquivo | Mudança |
|---|---|
| `src/site/consultas.py` | `montar_jogo` devolve `rodada`, ou `None` se o banco não tiver a coluna. Cobre `/jogos`, `/jogo/{id}`, `/jogador/{id}` e as APIs deles |
| `src/site/consultas_projecao.py` | `get_projecao`: jogo com `rodada` nula recebe a do JSON, conforme o mando. Sem gravação e sem mudar `src/quack_tierlist/` |
| `src/site/templates/jogos.html` | Coluna "Rod." condicional, com o `colspan` ajustado |
| `src/site/templates/jogo.html` | "data · Rodada 5 · ID", omitindo a rodada quando não houver |
| `src/site/templates/jogador.html` | Coluna "Rod." condicional no histórico e linha "Rodada 5" no card "Maior zebra". A Copa usa este template e deve ficar igual |

`projecao_clube.html` já mostra a coluna e não muda.

### Banco de dados
- Schema: `quack_bet_2027_br.db`, tabela `jogos`, coluna nova `rodada INTEGER`, sem valor padrão.
- Escrita: só a coluna `rodada`, na inserção e pelo comando.
- Sem mudança: bancos de 2026, da Copa e da tierlist. Sem recálculo de pontos.
- Volta atrás: o código anterior funciona com a coluna extra.
- Precisa de autorização explícita: (1) criar a coluna em produção, no primeiro start após o deploy; (2) gravar a rodada nos 380 jogos existentes pelo comando, inclusive substituindo valores diferentes do JSON; (3) gravar a rodada nos jogos inseridos ou recadastrados pela sincronização.
- Deploy (usuário): parar o bot, backup do `quack_bet_2027_br.db`, subir o código sem `data/`, iniciar e usar `/sincronizar_rodadas`, de preferência antes de 22/01/2027. Depois de conferir, abrir a task de remoção.

### Comandos
- Novo e temporário: `/sincronizar_rodadas`, sem parâmetros, só `quack mod`.
- Alterados só no texto: `/proximos_jogos`, `/registrar_resultado`, `/arquivar_jogo`, `/listar_jogos`, `/listar_palpites`. `src/schedule.py` não muda.

### Como verificar
Em cópias dos bancos numa pasta temporária, com Discord e ESPN simulados e sem importar `main.py`.

| Critério de aceitação | Verificação |
|---|---|
| 380 jogos, 10 por rodada | Setup e gravação na cópia de 2027; contar por `rodada` |
| Vila Nova x Novorizontino na 33 | Consultar o confronto depois da gravação |
| Resto do banco idêntico | Usuários, palpites e jogos de vários status na cópia; comparar as três tabelas antes e depois, sem a coluna `rodada` |
| Rodar de novo não altera nada | Segunda execução: 0 atualizados, 380 já certos, conteúdo idêntico |
| Só `quack mod` | Checagem e recusa com interação simulada, com e sem o cargo |
| Rodada mantida após sincronização | ESPN com data e ID diferentes; jogo novo; adiamento acima de 5 dias, que recadastra com a mesma rodada |
| Todos os lugares mostram a rodada | Cada embed e resposta do bot; telas e APIs do site em desktop e celular |
| Sem "None" nem erro | Repetir com a coluna vazia e com o banco de 2027 sem a coluna (site) |
| 2026 e Copa funcionando | Jogos, jogo e jogador de `/2026` e da Copa: sem coluna "Rod.", e a Copa ainda com a fase |
| Remover o comando não afeta o resto | Tirar os dois arquivos temporários de uma cópia do código e repetir exibição e inserção |

Também: setup duas vezes, em banco novo e existente; erro no meio da gravação (nada gravado); edição das mensagens de status 1 e 2, inclusive com falha; página do time de 2027 (criar banco temporário da tierlist, não há cópia na worktree).

### Riscos
- Deploy: enviar `data/` junto com o código pode sobrescrever o banco de produção. Backup antes.
- Aviso de jogo remarcado fica só em memória: se o bot reiniciar e o comando editar a mensagem, essa linha some. Usar o comando antes das primeiras postagens evita o caso.
- Cache do site: a rodada pode demorar um pouco a aparecer.
- Um erro no JSON se repetiria a cada recadastro. A lista já foi conferida com os 380 confrontos.
- O hook de dados vai pedir confirmação no `ALTER TABLE`.

## Impacto nos dados
**Veredito do guardião (plano): LIBERADO COM CONDIÇÕES.** Coluna aditiva; nenhum ponto, palpite, resultado, status ou data muda. `usuarios`, `palpites`, 2026, Copa e tierlist não são alterados. O `.jsonl` ganha a rodada sozinho (`_apagar_jogo` usa `SELECT *`).

Condições na implementação:
1. Setup: `ALTER` depois do `CREATE TABLE`, só se a coluna faltar; fechar a conexão mesmo com erro; não engolir a falha.
2. `rodada_do_jogo` devolve `int` (as chaves do JSON são texto).
3. JSON ausente ou inválido: na sincronização, aviso no log e jogo inserido sem rodada, sem exceção em `_inserir_jogo`; no comando, recusar com mensagem clara, sem gravar.
4. Comando: carregar o JSON antes do `BEGIN IMMEDIATE`; dentro da transação, só leitura e `UPDATE`.
5. Se `bot.get_cog("QuackBetApostas")` devolver `None`, o comando recusa sem gravar.
6. Log com `id`, rodada anterior e nova quando um valor já preenchido for substituído.
7. Site: testar a coluna com `"rodada" in row.keys()`.
8. Copa também usa `jogo.html` e já tem o campo `rodada`: não mostrar fase e "Rodada N" juntas; o mesmo na coluna "Rod." do histórico.

Condições nos testes (cópia temporária):
9. `ALTER` com leitura do site aberta; JSON ausente na sincronização, no adiamento e no comando; `/registrar_resultado` ao mesmo tempo que o comando, conferindo os pontos.

Condições no deploy (usuário):
10. Com o bot parado e antes do primeiro start, copiar `quack_bet_2027_br.db` e o `.jsonl`, se existir.
11. Prévia: rodar setup e gravação numa cópia recente da produção e conferir.
12. Excluir do pacote a `data/` da raiz, mas não a `src/data/`.
13. No primeiro start, conferir no log se os comandos foram sincronizados.

## Design escolhido
Sem opções de design, por decisão do usuário: usar a forma mais simples, seguindo o que já existe (coluna "Rod." como em `projecao_clube.html`, linha de dados de `jogo.html` como a fase da Copa, estilos existentes no card "Maior zebra").

## Qualidade (aplicadas / só listadas)
Aplicadas: Q1 mandante e visitante sem inverter tupla (`consultas_projecao.py`); Q2 comentário sobre a Copa (`jogo.html`); Q3 f-string redundante (`quack_bet_aposta.py`); Q4 docstring (`rodadas_br.py`). Só listadas: nenhuma.

Observação do guardião, não aplicada: se o JSON faltar, `rodada_do_jogo` imprime um aviso por jogo (até cerca de 760 por cálculo da projeção). Avisar uma vez por temporada resolveria.

## Arquivos alterados
Bot: `commands/quack_bet.py`, `commands/quack_bet_aposta.py`, `src/quack_bet/quack_banco.py`, `src/utils/rodadas_br.py` (novo), `src/data/rodadas_br_2027.json` (novo), `src/quack_bet/sincronizar_rodadas.py` e `commands/sincronizar_rodadas.py` (novos, temporários).

Site: `src/site/consultas.py`, `src/site/consultas_projecao.py`, `src/site/templates/jogos.html`, `src/site/templates/jogo.html`, `src/site/templates/jogador.html`.

Documentação: `.claude/rules/` (`sincronizar_rodadas.md` novo, `README.md`, `quack_bet_aposta.md`, `quack_bet.md`, `site.md`, `quack_tierlist.md`, `arquitetura.md`), `CLAUDE.md`, `README.md`, `docs/planejamento_brasileirao_2027.md`, `docs/pendencias/comandos-admin-sem-permissao.md`.

## Testes
**Bateria completa: PASSOU**, sem falhas, em cópia do código e dos bancos, com Discord e ESPN simulados. Os 10 critérios de aceitação passaram, e também:
- setup duas vezes em banco novo e existente; `ALTER` com leitura aberta por 2 s (conclui) e por 8 s (falha sem deixar nada pela metade, e a nova tentativa conclui);
- comando com JSON ausente ou inválido, sem Cog, sem cargo, com erro no meio (nada gravado) e junto com `/registrar_resultado` (pontos corretos);
- mudança de data e de ID, jogo novo e adiado recadastrado com a mesma rodada;
- site de 2027 nos quatro estados do banco (sem coluna, vazia, parcial, completa); 2026 e Copa iguais ao `HEAD` em 1212 páginas e APIs; desktop e celular (390px).

**Reteste após Q1 a Q4: PASSOU.** Repetidos: projeção de 2027 (20 times), um time de 2026, `/jogo` com e sem rodada, `/copa/jogo` e embed de palpites. Não repetido: o resto da bateria, porque as correções não o alcançam; e o guardião, porque nenhuma consulta ou gravação mudou.

Não testado: Discord e ESPN reais, agendador, banco atual de produção, aviso de "remarcado" perdido após reinício, site de 2027 sem o arquivo da tierlist de 2027.

## Revisão
**APROVADO.** Sem bugs nem extras. Quatro ajustes menores, só de documentação, devolvidos ao `documentador`: `site.md` na lista de remoção e `quack_bet_aposta.py` no `paths:` de `sincronizar_rodadas.md`; efeito real de uma falha no `ALTER` em `quack_bet_aposta.md`; criação da coluna em "Inicialização" de `quack_bet.md`.

## Fora do escopo
### `/listar_palpites` falha em jogo com muitos palpites
- Tipo: bug
- Gravidade: baixa
- Onde: `commands/quack_bet_aposta.py`, `listar_palpites`

**O que acontece:** a resposta é um texto único, sem divisão nem corte.
**Quando acontece:** quando passa de 2000 caracteres, o que o dev-bot estima em algumas dezenas de palpites.
**Impacto:** o envio falha e quem chamou o comando não recebe a lista.
**Sugestão:** paginar ou cortar com "e mais N".
- Etapa: dev-bot
- Destino: documentada em docs/pendencias/listar-palpites-falha-com-muitos-palpites.md

### A anotação de tipo de `/proximos_jogos` usa `Integration` no lugar de `Interaction`
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `commands/quack_bet.py`, assinatura do comando

**O que acontece:** o parâmetro `interaction` está anotado com a classe errada, e o `pyright` acusa erro.
**Quando acontece:** na checagem de tipos, sem efeito visto na execução.
**Impacto:** avisos que escondem outros problemas no arquivo.
**Sugestão:** trocar a anotação para `discord.Interaction`.
- Etapa: analista-qualidade
- Destino: já documentada em docs/pendencias/proximos-jogos-com-tipo-de-interacao-errado.md

### A ordem da liderança no ranking muda a cada reinício do site
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/consultas.py`, `get_liderancas`

**O que acontece:** posições da lista `lideranca.todos` de `/api/2026/ranking` trocam de lugar entre processos.
**Quando acontece:** reproduzido no `HEAD` variando `PYTHONHASHSEED`. Dentro do mesmo processo a ordem é estável.
**Impacto:** quem consulta vê a ordem mudar após um reinício. Parecem ser empates, sem confirmação.
**Sugestão:** acrescentar um desempate fixo, por exemplo o `user_id`.
- Etapa: testador
- Destino: já documentada em docs/pendencias/lideranca-com-empate-muda-de-ordem.md

### Jogos "a definir" da página do time aparecem com as rodadas fora de ordem
- Tipo: melhoria
- Gravidade: baixa
- Onde: `/projecao/{clube_id}`, tabela de jogos

**O que acontece:** com a coluna "Rod." agora preenchida, a sequência fica como 13, 9, 18, 26, 27.
**Quando acontece:** quando a base da tierlist não tem todos os jogos. Com a temporada toda sincronizada pela ESPN, deve ser raro.
**Impacto:** só visual. O plano decidiu não ordenar por rodada.
**Sugestão:** ordenar os "a definir" por rodada.
- Etapa: testador
- Destino: documentada em docs/pendencias/pagina-do-time-rodadas-fora-de-ordem.md

### Uma falha no setup de um Cog interrompe o carregamento dos comandos seguintes
- Tipo: risco
- Gravidade: baixa
- Onde: `main.py`, `load_commands` e `on_ready`

**O que acontece:** o `try` envolve o carregamento inteiro, então um erro em `quack_bet` pularia os Cogs seguintes, a sincronização de comandos e o agendador.
**Quando acontece:** por exemplo, se o `ALTER TABLE` encontrar o banco travado por mais de 5 s. No primeiro start é improvável, porque o site carrega depois.
**Impacto:** bot no ar sem parte das funções.
**Sugestão:** tratar o erro por extensão. No deploy, conferir o log do primeiro start.
- Etapa: testador
- Destino: já documentada em docs/pendencias/cog-com-erro-para-o-bot.md
