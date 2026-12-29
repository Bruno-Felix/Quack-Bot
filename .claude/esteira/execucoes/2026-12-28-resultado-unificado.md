# Unificar o resultado dos jogos: ESPN automática e registro manual com placar
- Data: 2026-12-28 · Issue: #56 · Branch: Bruno-Felix/unificar-o-resultado-dos-jogos-espn-automatica-e
- Pedido: o placar passa a ser a única informação de resultado, usada nos palpites e na projeção, venha da ESPN ou de uma pessoa. O primeiro resultado registrado vale e é definitivo. Texto completo na issue #56.
- Rota: bot. `dev-bot` → `guardiao-dados` (diff), `analista-qualidade` e `testador` em paralelo → `documentador` → `revisor` → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, árvore limpa, branch da worktree mantida, plugins iguais à tabela |
| Planejador | concluída | Plano entregue; áreas: bot; sem site |
| ⛔ Entrevista | concluída | 1 rodada, 4 perguntas respondidas |
| Guardião de dados (plano) | concluída | LIBERADO COM CONDIÇÕES (14) |
| ⛔ Plano e dados | concluída | Aprovado com as condições e com a correção da corrida do `/arquivar_jogo`; quatro mudanças de dados autorizadas |
| dev-bot | concluída | 8 arquivos; verificação própria em cópia temporária passou |
| Guardião de dados (diff) | concluída | APROVADO, com condições só de deploy |
| Analista de qualidade | concluída | 4 sugestões: 3 a aplicar, 1 só listada |
| Testador | concluída | PASSOU nos 12 itens e nos extras |
| Correções (volta 1 de 2) | concluída | Q1, Q2 e Q3 aplicadas |
| Reteste da volta 1 | concluída | Testador: PASSOU; guardião: APROVADO |
| Documentador | concluída | 12 arquivos `.md`; 2 pendências resolvidas removidas |
| Revisor | concluída | APROVADO; 1 ajuste menor de documentação, corrigido |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/63 |
| Pendências (conversa) | concluída | Usuário preferiu não conversar agora; 8 achados documentados |
| Conflito com a `develop` (#61, rodada dos jogos) | concluída | Usuário aprovou: merge da `develop`, rodada também nas mensagens de resultado, bateria completa, guardião e revisor |
| dev-bot (conflito) | concluída | 2 arquivos em conflito resolvidos; `resultados.py` passa a ler a rodada |
| Conferências (conflito) | concluída | Testador: PASSOU na bateria completa; guardião: APROVADO |
| Documentador (conflito) | concluída | 7 `.md` em conflito resolvidos e `sincronizar_rodadas.md` ajustado |
| Revisor (conflito) | concluída | APROVADO; ordem do roteiro de deploy corrigida |

## Decisões da entrevista
### Rodada 1
| Decisão | Escolha | Origem |
|---|---|---|
| Placar da ESPN na projeção de jogo com palpites | Só junto com o registro do resultado (automático ou manual). Jogos em status 1 e 2 não recebem placar pela sincronização da projeção | usuário |
| Conferência do placar da ESPN | Mesmo placar em duas consultas, com 20 minutos ou mais entre elas. Placar diferente recomeça a contagem. O manual é aceito no intervalo | usuário |
| Aviso de falha do automático | 2h30 após o início do jogo, se ainda sem resultado (resposta própria do usuário, no lugar das 4h recomendadas). Um aviso por jogo, reunidos por ciclo | usuário |
| Registro manual com jogo em andamento | Recusado antes de 1h45 do início, dizendo a partir de que horas pode | usuário |
| Transação | Única nos dois bancos: finaliza, pontua e grava na projeção, ou nada | assumida |
| Localização na projeção | Pelo confronto; se não existir, é criado | assumida |
| Correção de placar pela ESPN depois do registro | Ignorada; data e horário continuam atualizando | assumida |
| Quando roda o automático | `:00` e `:30`, depois do fechamento; `/catalogar_jogos` não registra | assumida |
| Concorrência | Mesma trava para manual e automático, com nova conferência do status ao gravar | assumida |
| Dois eventos da ESPN no mesmo confronto | Não registra e avisa | assumida |
| Confirmação manual | Só para quem usou o comando, Confirmar/Cancelar, expira em 2 minutos; recusado se a ESPN registrar antes | assumida |
| Resultado manual | Publicado no canal, indicando que foi na mão | assumida |
| Gols | Negativos recusados, placar alto aceito | assumida |
| Mensagem de resultado | Confronto, placar, acertadores, pontos e ID; se o envio falhar, tenta no ciclo seguinte | assumida |
| Controle de avisos | Em memória, sem mudar o schema | assumida |
| Status 0 e 4 | Continuam recebendo o placar da ESPN na projeção, sem pontuar | assumida |
| Aparência do site | Não muda | assumida |

### Na aprovação do plano
| Decisão | Escolha | Origem |
|---|---|---|
| Corrida do `/arquivar_jogo` | Entra nesta task: fechamento exige status 0 ou 1, postagem exige status 0, comando usa a trava da rotina | usuário |
| Status 0 e 4 na projeção | A ESPN continua podendo corrigir ou retirar o placar | usuário |
| Adiado por mais de 5 dias e não apagado | Avisar no canal sem pontuar; um mod registra na mão ou arquiva | usuário |

**Mudanças de dados autorizadas pelo usuário (2026-12-28):**
1. O bot finaliza jogos e soma pontos sozinho, de forma definitiva, após duas consultas iguais da ESPN.
2. Palpites e projeção gravados juntos: se o banco da tierlist falhar, ninguém pontua até resolver.
3. O placar do registro substitui um que a projeção já tenha.
4. Jogo postado cujos palpites não fecham fica sem placar na projeção até ser arquivado.

## Plano aprovado
Versão consolidada: o plano do `planejador` já com as condições do guardião e a proteção dos arquivados. Sem mudança de schema, migração ou recálculo.

### Arquivos
| Arquivo | Mudança |
|---|---|
| `src/quack_bet/resultados.py` (novo) | Calcular 1/E/2 pelo placar, registrar nos dois bancos, validar o manual (status e 1h45), controlar as duas consultas, escolher os jogos a avisar, com o motivo |
| `src/quack_bet/quack_banco.py` | Remove o `registrar_resultado` antigo. `pontuar_usuarios` usa o cursor recebido, sem conexão nem commit próprios; faixas e cálculo não mudam. `catalogar_novos_jogos` devolve também os jogos lidos da ESPN. Leitura dos confrontos controlados (status 1, 2 e 3). Fechamento só muda status 0 ou 1; postagem só muda status 0 |
| `src/quack_bet/endpoints_get_jogos.py` | Cada jogo traz placar, se foi encerrado e a situação da ESPN |
| `src/quack_tierlist/endpoints_espn.py` | Encerrado exige `STATUS_FULL_TIME`. Placar ausente ou inválido em jogo encerrado não derruba a sincronização |
| `src/quack_tierlist/tierlist_banco.py` | Nova regra de `salvar_partidas` e nova função que grava o placar do registro pelo confronto, com o cursor recebido |
| `src/utils/bancos.py` | Auxiliar para abrir banco com escrita sem criar o arquivo (`mode=rw`). Nenhuma constante muda |
| `commands/quack_bet_aposta.py` | Etapa de resultados na rotina, novo `/registrar_resultado`, confirmação, mensagens, fila de reenvio, `/arquivar_jogo` sob a trava |
| `commands/quack_tierlist.py` | `sincronizar()` lê os confrontos controlados e os passa para `salvar_partidas` |

### Registro
1. Abre o banco dos palpites e anexa o da tierlist, ambos em `mode=rw`. `ATTACH` antes de `BEGIN IMMEDIATE`, sem `executescript` nem commit intermediário, com `rollback` e `close` garantidos.
2. Recusa se `main` ou o banco anexado estiver em journal WAL, `memory` ou `off`, ou se `TEMPORADA_QUACK_BET` e `TEMPORADA_TIERLIST` forem diferentes.
3. Relê o jogo pelo ID interno e exige status 2. Recusa se houver mais de um jogo com o mesmo `partida_id` ou confronto.
4. Muda para status 3 com o resultado (`WHERE id = ? AND status = 2`), pontua e grava o placar na projeção. Cada `UPDATE` (jogo, cada usuário, projeção) exige `rowcount == 1`.
5. Um único commit. Qualquer erro desfaz tudo.
6. Log de cada registro: ID interno, `partida_id`, placar, origem, quem registrou, pontos e acertadores.

### Projeção
- O registro grava em uma só linha do confronto, nesta preferência: a que já tem placar, a de mesmo `partida_id`, a de data mais recente. Sem nenhuma, insere, tratando um `partida_id` já usado por outro confronto. Um placar já existente é substituído pelo do registro.
- Se o confronto já tiver duas linhas com placar, desfaz tudo e avisa, sem apagar nenhuma.
- **Status 1, 2 e 3 (controlados):** a sincronização nunca grava, altera nem apaga placar. A proteção é pelo confronto. Data e horário continuam atualizando.
- **Status 0 e 4:** a ESPN grava, corrige e retira o placar. Placar inválido em jogo encerrado mantém o anterior.
- Uma linha com placar nunca muda de confronto quando a ESPN troca o ID. A sincronização não grava placar numa segunda linha do mesmo confronto.
- Os confrontos controlados são lidos em `mode=ro`, depois de baixar os dados da ESPN e logo antes de gravar, no banco de palpites do ano de `TEMPORADA_TIERLIST`. Falha na leitura cancela a sincronização da projeção. Só a ausência do arquivo significa "nenhum controlado".
- `salvar_partidas` faz `rollback` e `close` em caso de erro.

### Rotina (`:00` e `:30`)
- Ordem: sincronizar, editar mensagens, fechar palpites, registrar resultados, enviar confirmações e avisos, postar jogos.
- Usa só a consulta daquele ciclo. Falha na sincronização vira o motivo do aviso.
- Aceita só `STATUS_FULL_TIME`. Outro encerramento gera aviso.
- Mesmo placar em duas consultas com 20 minutos ou mais. Placar diferente recomeça; jogo de volta a não encerrado zera; consulta que falha não conta nem zera.
- Adiamento acima da tolerância de 5 dias (`_passa_da_tolerancia`) sem ter sido apagado: não registra e avisa.
- Contagem, avisos dados e mensagens pendentes ficam em memória. O aviso só é marcado depois de enviado. Se o jogo mudar de dia, pode ser avisado de novo.
- `/catalogar_jogos` não registra resultados.

### Aviso, passadas 2h30 do início
| Situação | O que faz |
|---|---|
| Placar visto uma vez, aguardando a segunda consulta | Não avisa |
| ESPN ainda não encerrou | Avisa: "a ESPN ainda não encerrou o jogo" |
| ESPN fora do ar ou sincronização com erro | Avisa, com o motivo |
| Placar mudou entre as consultas | Avisa e recomeça a contagem |
| Ausente, adiado, duplicado, sem placar ou situação desconhecida | Avisa, com o motivo |
| Erro ao gravar | Avisa, com o motivo |

O aviso não encerra as tentativas. O texto diz que o bot continua tentando e que um mod já pode usar o comando.

### Comando `/registrar_resultado partida_id gols_casa gols_visitante`
1. Checa o cargo `quack mod` e valida placar, status, horário mínimo (1h45) e existência do jogo.
2. Mostra só para o mod o confronto, o placar, o resultado calculado, o ID e o alerta de que não há como corrigir, com Confirmar e Cancelar por 2 minutos.
3. Ao confirmar, pega a trava da rotina e valida tudo de novo antes de gravar.
4. Responde em privado e publica no canal, com a indicação "registrado na mão".

Banco acessado por `asyncio.to_thread`. `src/schedule.py` e `src/site/` não mudam.

### Como verificar
Numa cópia temporária, seguindo `docs/como_testar.md`, sem importar `main.py`, com Discord e ESPN simulados e o banco da tierlist criado pelo Cog:
1. Automático: placar visto uma vez não registra; repetido 20 minutos depois, finaliza, pontua, aparece na projeção e gera uma confirmação.
2. Prazo: cada linha da tabela das 2h30, com o exemplo das 16:00 encerrado às 18:05, sem repetir aviso.
3. Manual: vitória, empate e derrota; recusa com 1h44 e aceite com 1h45; recusa nos status 0, 1, 3 e 4; cancelar e expirar sem gravar.
4. Definitivo: depois do manual, sincronizar com outro placar, sem placar e com outro `partida_id`.
5. Projeção: status 1 ou 2 não recebe placar da sincronização; 0 ou 4 recebe, corrige e retira.
6. Simultâneo: manual e automático juntos pontuam uma vez só.
7. Falhas: erro na pontuação, na projeção e banco da tierlist ausente deixam os dois bancos intactos, sem criar arquivo; depois o manual funciona.
8. Permissão: sem o cargo, recusado.
9. Mensagens: falha de envio mantém o resultado e tenta no ciclo seguinte.
10. Bancos de 2026 e da Copa com o mesmo hash.
11. Condições 1 a 5 do guardião: troca de ID, `partida_id` de outro confronto, adiado acima da tolerância, falha na leitura dos controlados, duas linhas com placar.
12. Arquivamento durante o fechamento e durante a postagem: o jogo continua em status 4.

### Riscos
- Jogo com paralisação ou acréscimos longos pode gerar aviso às 2h30.
- Reiniciar recomeça a contagem, pode repetir aviso e perde mensagens não enviadas.
- Duas consultas iguais e erradas viram resultado definitivo.
- Não testável aqui: permissões, botões e mensagens no Discord real, e o journal dos bancos de produção.

## Impacto nos dados
Veredito do plano: **LIBERADO COM CONDIÇÕES**. As condições 1 a 9 (projeto e implementação) e 10 (testes) estão no plano consolidado.

- `quack_bet_2027_br.db`: escreve `jogos.status`, `jogos.resultado`, `usuarios.pontos`, `usuarios.acertos`. Não reversível pelo bot.
- `quack_bet_2027_br_tierlist.db`: escreve em `partidas`. `votos`, `votacoes` e `tierlists` intactas.
- 2026, Copa, aniversário e guess: nenhuma escrita.

**Condições de deploy:**
- 11. Subir antes de 27/01/2027, data do primeiro jogo.
- 12. Com o bot parado, copiar juntos os dois bancos de 2027 e o `.jsonl`; conferir que não há `-journal`, `-wal` nem `-shm` e que `PRAGMA journal_mode` é `delete`; enviar o código sem `data/` nem `*.db`.
- 13. Fazer e restaurar o backup dos dois bancos sempre juntos.
- 14. Voltar ao código antigo não quebra o schema, mas a sincronização volta a sobrescrever os placares manuais.

## Design escolhido
Não se aplica (o site não muda).

## Qualidade (aplicadas / só listadas)
**Aplicadas:**
- Q1: `get_confrontos_controlados` usa `chave_confronto`, a mesma função que faz a comparação na projeção.
- Q2: tipar `mensagem` da confirmação e sair de `on_timeout` se ela for `None`.
- Q3: trocar o nome `l` por `linha` num lambda.

**Só listada:**
- Q4: fechar a conexão de `atualizar_message_id` com `try/finally` (`src/quack_bet/quack_banco.py`).

## Arquivos alterados
- `src/quack_bet/resultados.py` (novo)
- `src/quack_bet/quack_banco.py`
- `src/quack_bet/endpoints_get_jogos.py`
- `src/quack_tierlist/endpoints_espn.py`
- `src/quack_tierlist/tierlist_banco.py`
- `src/utils/bancos.py`
- `commands/quack_bet_aposta.py`
- `commands/quack_tierlist.py`

**Decisões do dev-bot onde o plano deixava margem:**
- Fechamento que não casa com o status faz `rollback`: nenhum palpite ou usuário é gravado e a mensagem de encerramento não sai.
- Postagem que não casa com o status apaga a mensagem recém-enviada.
- Jogo ausente, adiado, duplicado, sem placar ou não encerrado zera a contagem das duas consultas.
- Encerrado exige `completed` e `STATUS_FULL_TIME`. Em status 0 e 4, outro encerramento retira o placar da projeção.
- ID de linha com placar reaproveitado em outro jogo: atualiza a linha que o outro confronto já tem; se não houver, não grava e registra no log.
- Registro na projeção com ID já ocupado: a linha nova recebe um ID negativo.
- Aviso de encerramento desconhecido mostra o código da situação da ESPN.
- `_passa_da_tolerancia` virou `passa_da_tolerancia`.

**Documentação:** `CLAUDE.md`, `README.md`, `.claude/rules/` (`README.md`, `arquitetura.md`, `quack_bet_aposta.md`, `quack_tierlist.md`), `docs/planejamento_brasileirao_2027.md` e, em `docs/pendencias/`, `comandos-admin-sem-permissao.md`, `comandos-quack-bet-sem-resposta-em-erro.md`, `fechamento-segura-o-banco.md`, `operacoes-bloqueiam-o-bot.md` e `jogos-duplicados-se-espn-trocar-id.md`.

**Pendências resolvidas e removidas:** `registrar-resultado-pode-ficar-sem-pontuar.md` e `arquivamento-pode-ser-desfeito.md`.

## Testes
**Bateria completa (testador): PASSOU.** Cópias temporárias, Discord e ESPN simulados; hash de `data/` igual antes e depois.
- 12 itens de "Como verificar" passaram.
- ESPN real (só leitura): em 2026, 380 jogos `STATUS_FULL_TIME` com placar igual ao campo `winner` e 3 `STATUS_POSTPONED` tratados como não encerrados; em 2027, 380 agendados.
- Os dois Cogs carregam num bot sem conectar, com os parâmetros certos do comando.
- Site: 22 rotas com 200 depois dos registros, com resultado, pontos e placar.

**Reteste da volta 1: PASSOU.** Repetidos os itens 4, 5 e 11, a parte do item 3 que usa a tela de confirmação, a carga dos Cogs, a ordem de import e os hashes. Não repetidos: itens 1, 2, 6 a 9 e 12, o site e a ESPN real, porque a correção só trocou a função da chave do confronto por outra idêntica, um nome de variável e a expiração da confirmação.

**Não testado:** Discord real (cargo, mensagem privada, botões, expiração no cliente, atualização dos parâmetros), journal dos bancos de produção, ESPN a partir da Square Cloud, jogo encerrado de 2027, disparo pelo agendador, queda do processo no meio do commit.

## Revisão
**APROVADO**, sem problema bloqueante. O revisor repetiu em cópia própria as duas consultas, o placar definitivo, 6 registros simultâneos, as falhas com `rollback` e o aviso único.

Ajuste menor: `docs/pendencias/conexoes-sqlite-podem-ficar-abertas.md` citava `salvar_partidas`, que agora fecha a conexão. Corrigido pelo `documentador`.

**A conferir depois do deploy:** registro automático com um jogo real de 2027, recusa sem o cargo e parâmetros novos no Discord, botões e expiração da confirmação, `PRAGMA journal_mode` igual a `delete` nos dois bancos e permissão do bot para publicar no canal.

## Merge com a `develop` (#61, issue #60), 29/12/2026
- **Código:** valem o fluxo de resultado da #56 e a rodada da #60. O `registrar_resultado` antigo continua removido.
- **Rodada nas mensagens de resultado** (aprovado pelo usuário): resultado publicado, confirmação privada e aviso de falha. Jogo sem rodada sai como antes.
- **Testes:** os 12 itens refeitos, mais banco sem a coluna `rodada`, `/sincronizar_rodadas` junto com o registro e a rotina, ciclo de vida da rodada, 6 Cogs com 15 comandos e o site de 2027, 2026 e Copa. Nenhuma falha no código.
- **Qualidade:** não repetida, porque a resolução só juntou os dois lados e incluiu a rodada.
- **Deploy combinado das duas issues:** de preferência antes de 22/01/2027, quando começam as postagens. Prévia numa cópia do banco de produção; bot parado; conferir o journal `delete`; backup dos dois bancos e do `.jsonl` antes do primeiro start; enviar `src/data/`, mas não a `data/` da raiz nem `*.db`; depois usar `/sincronizar_rodadas` uma vez.

## Fora do escopo

### `quack_tierlist.md` ainda descreve o calendário incompleto como se os jogos viessem do Cartola
- Tipo: documentação
- Gravidade: baixa
- Onde: `.claude/rules/quack_tierlist.md`, parágrafo "Calendário incompleto"

**O que acontece:** o texto diz que a projeção vale para os 38 jogos "mesmo que o Cartola só publique a rodada atual". Em outros trechos, o mesmo documento diz que os jogos de 2027 vêm da ESPN.
**Quando acontece:** ao ler o documento.
**Impacto:** quem lê pode achar que o Cartola ainda é usado.
**Sugestão:** trocar a frase para se referir à ESPN.
- Etapa: documentador (conflito)
- Destino: documentada em docs/pendencias/tierlist-doc-cita-cartola-no-calendario.md

### O planejamento de 2027 ainda fala em registrar quatro jogos de 2026
- Tipo: documentação
- Gravidade: baixa
- Onde: `docs/planejamento_brasileirao_2027.md`, "Jogos pendentes de 2026"

**O que acontece:** o texto diz "Quando registrados, pagam pela regra de 2026", mas o bot só registra resultados na temporada ativa (2027). O próprio documento diz isso no roteiro da virada.
**Quando acontece:** ao ler a seção. Já era assim antes desta task.
**Impacto:** alguém pode tentar registrar um jogo de 2026 pelo comando e não conseguir.
**Sugestão:** reescrever a seção com o que foi feito com esses jogos, o que não foi confirmado.
- Etapa: documentador
- Destino: documentada em docs/pendencias/planejamento-2027-manda-registrar-jogos-de-2026.md

### Linha com ID negativo pode deixar o confronto repetido na projeção
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_tierlist/tierlist_banco.py`, `_linha_alvo` e `_id_livre`

**O que acontece:** o registro cria a linha com ID -1. Quando a ESPN traz o ID verdadeiro, a sincronização grava uma segunda linha do confronto, sem placar.
**Quando acontece:** a projeção ainda não tem o confronto e o `partida_id` dele está em outro confronto sem placar. Exige que a ESPN reaproveite um ID, o que é raro.
**Impacto:** os dois times ficam com um jogo a mais, e a projeção e a simulação saem infladas. Placar e pontos não são afetados.
**Sugestão:** em `_linha_alvo`, se o confronto já tiver uma linha de ID negativo, gravar nela, ou tratar junto da pendência que identifica a partida pelo confronto.
- Etapa: guardiao-dados (diff) e testador
- Destino: documentada em docs/pendencias/linha-com-id-negativo-repete-confronto-na-projecao.md

### `/arquivar_jogo` pode arquivar o jogo recém-remarcado
- Tipo: risco
- Gravidade: baixa
- Onde: `commands/quack_bet_aposta.py`, `arquivar_jogo`

**O que acontece:** o comando espera a trava e depois busca só pelo `partida_id`. No teste, arquivou o jogo recadastrado (status 0), e não o antigo.
**Quando acontece:** um mod arquiva um jogo adiado enquanto a rotina o apaga e recadastra com o mesmo ID.
**Impacto:** o jogo remarcado não é postado, e não há comando para desarquivar.
**Sugestão:** ler o ID interno antes da trava e recusar se ele mudou, como `registrar_manual` já faz.
- Etapa: guardiao-dados (diff)
- Destino: documentada em docs/pendencias/arquivar-jogo-pode-arquivar-o-remarcado.md

### O aviso no canal mostra o caminho do banco no servidor
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/quack_bet/resultados.py`, `_processar_jogo`

**O que acontece:** o texto do erro do SQLite vai inteiro para o canal, com o caminho completo do arquivo.
**Quando acontece:** o banco da tierlist não existe ou não abre. A resposta privada ao mod tem o mesmo texto.
**Impacto:** expõe a estrutura de pastas do servidor. Nenhum dado é afetado.
**Sugestão:** mensagem genérica no canal e o detalhe só no log.
- Etapa: guardiao-dados (diff)
- Destino: documentada em docs/pendencias/aviso-de-resultado-mostra-caminho-do-banco.md

### Falha ao adicionar reação deixa o jogo para ser postado de novo
- Tipo: risco
- Gravidade: baixa
- Onde: `commands/quack_bet_aposta.py`, `postar_jogos`

**O que acontece:** se `add_reaction` falhar depois do `channel.send`, a exceção vai para o log, a mensagem fica no canal e o jogo continua com status 0.
**Quando acontece:** erro do Discord ou falta de permissão para reagir.
**Impacto:** o ciclo de postagem seguinte publica o mesmo jogo de novo, e os membros podem reagir na mensagem que o bot não lê.
**Sugestão:** apagar a mensagem também quando as reações ou a gravação falharem. O comportamento já existia antes desta task.
- Etapa: analista-qualidade
- Destino: documentada em docs/pendencias/falha-na-reacao-posta-o-jogo-de-novo.md

### Aviso de adiado sem data sai pouco antes de o jogo ser apagado
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/quack_bet/resultados.py`, `_motivo_sem_placar`

**O que acontece:** o aviso diz que o bot continua tentando e que um mod já pode usar o comando. Na segunda detecção, 20 minutos ou mais depois, a regra de adiamento apaga o jogo e os palpites.
**Quando acontece:** jogo em status 2 que a ESPN passa a mostrar como adiado, sem nova data, passadas 2h30 do horário original.
**Impacto:** o mod pode ler o aviso e já não encontrar o jogo.
**Sugestão:** um texto próprio para esse motivo.
- Etapa: testador
- Destino: documentada em docs/pendencias/aviso-de-adiado-sai-antes-de-o-jogo-ser-apagado.md

### Jogo com palpites que não fecham fica sem resultado e sem aviso
- Tipo: melhoria
- Gravidade: média
- Onde: `src/quack_bet/resultados.py`, `processar_resultados`

**O que acontece:** só jogos em status 2 são avisados.
**Quando acontece:** a mensagem do jogo é apagada ou não pode ser lida, e o jogo fica em status 1.
**Impacto:** só o log mostra o problema; a projeção fica sem o placar até alguém arquivar.
**Sugestão:** um aviso próprio para status 1 após 2h30, orientando o `/arquivar_jogo`.
- Etapa: dev-bot
- Destino: documentada em docs/pendencias/jogo-em-status-1-fica-sem-resultado-e-sem-aviso.md

### Troca de ID pela ESPN impede corrigir o placar antigo da projeção
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_tierlist/tierlist_banco.py`, `_placar_a_gravar`

**O que acontece:** como a segunda linha do confronto não recebe placar, a linha antiga mantém o dela.
**Quando acontece:** jogo em status 0 ou 4 (ou fora do Quack Bet) que já tem placar, e a ESPN passa a publicá-lo com outro ID e outro placar.
**Impacto:** a projeção mostra o placar antigo e não há comando para corrigir.
**Sugestão:** tratar junto da pendência que identifica a partida pelo confronto.
- Etapa: dev-bot
- Destino: documentada em docs/pendencias/projecao-nao-corrige-placar-se-espn-trocar-id.md

### Arquivamento pode ser desfeito por uma corrida com o fechamento
- Tipo: bug
- Gravidade: média
- Onde: `src/quack_bet/quack_banco.py`, `_fechar_jogo` e `atualizar_message_id`

**O que acontece:** os dois `UPDATE` mudam o status sem conferir o atual, e `/arquivar_jogo` não usa a trava da rotina.
**Quando acontece:** um mod arquiva o jogo enquanto o bot lê as reações ou posta a mensagem.
**Impacto:** o jogo volta para status 2 ou 1. Com o registro automático, um jogo arquivado poderia passar a pontuar sozinho.
**Sugestão:** exigir `status IN (0, 1)` no fechamento e `status = 0` na postagem, e usar a trava em `/arquivar_jogo`.
- Etapa: guardiao-dados (plano)
- Destino: incluída nesta task pelo usuário (já estava em docs/pendencias/arquivamento-pode-ser-desfeito.md)

### Troca de ID pela ESPN deixa jogo repetido na projeção
- Tipo: bug
- Gravidade: média
- Onde: `src/quack_tierlist/tierlist_banco.py`, `salvar_partidas`

**O que acontece:** a partida é identificada só pelo `partida_id`, e a linha antiga não é removida.
**Quando acontece:** a ESPN cria outro evento para o mesmo confronto, por exemplo num adiamento.
**Impacto:** o time fica com 39 jogos, e a projeção e a simulação finais saem infladas. A condição 5 evita só o placar em dobro.
**Sugestão:** identificar a partida pelo confronto, como o Quack Bet já faz.
- Etapa: guardiao-dados (plano)
- Destino: já documentada em docs/pendencias/jogos-duplicados-se-espn-trocar-id.md
