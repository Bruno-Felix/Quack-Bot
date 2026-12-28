# Apagar e repostar jogos adiados do Quack Bet
- Data: 2026-12-28 · Issue: #29 · Branch: Bruno-Felix/apagar-e-repostar-jogos-adiados-do-quack-bet
- Pedido: detectar pela ESPN os jogos adiados (status 1 ou 2), apagar o jogo antigo com os palpites e postar de novo perto da nova data. Até 5 dias de diferença, mantém os palpites e só atualiza a data. Texto completo na issue.
- Rota: bot (`guardiao-dados` → plano → `dev-bot` → conferências → `documentador` → `revisor`)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, worktree limpa, plugins iguais à tabela |
| Planejador (entrevista) | concluída | 2 rodadas |
| Planejador (plano, versão 1) | concluída | Área: bot, sem site |
| Guardião de dados (versão 1) | concluída | Liberado com condições |
| ⛔ Aprovação do plano (versão 1) | concluída | Ajuste pedido: volta o limite de 5 dias |
| ⛔ Autorização dos dados | concluída | Exclusão automática autorizada, com cópia em arquivo; nova data só com horário confirmado |
| Planejador (versão 2) | concluída | Sem novas perguntas |
| Guardião de dados (versão 2) | concluída | Liberado com condições (4 novas) |
| ⛔ Aprovação do plano (versão 2) | concluída | Aprovado, com 20 minutos, limite de 10 e edição do `.gitignore` pela conversa principal |
| ⛔ Autorização: nova data no status 2 | concluída | Autorizada, para mudança de até 5 dias |
| dev-bot | concluída | Sem desvios do plano |
| Guardião de dados (diff) | concluída | Aprovado; condição 12 fica para o deploy |
| Analista de qualidade | concluída | 3 sugestões |
| Testador | concluída | Casos 1 a 34 passaram; 1 falha extra em `editar_embeds_pendentes` |
| Correção, volta 1 (dev-bot) | concluída | Falha do testador (Q1) e Q3 |
| Reteste da volta 1 | concluída | Testador passou; guardião aprovou a correção |
| Documentador | concluída | 10 arquivos; nenhuma pendência resolvida por completo |
| Revisor | concluída | Aprovado; 3 observações menores |
| PR | concluída | PR desta branch para a `develop` |

## Decisões da entrevista
A rodada 3 prevalece sobre as anteriores.

| Rodada | Decisão | Escolha | Origem |
|---|---|---|---|
| 1 | Adiamento descoberto tarde demais | Não apagar e avisar no log; um mod decide | usuário |
| 1 | Quando apagar | Após 2 sincronizações seguidas mostrando o adiamento (memória) | usuário |
| 1 | Aviso no canal | Não: só edita a mensagem antiga, porque a repostagem já avisa | usuário |
| 1 e 2 | Apagar em qualquer mudança para dia posterior, sem o limite de 5 dias | **Anulada na rodada 3** | usuário |
| 2 | Antecipação | Mantém os palpites e só atualiza a data | usuário |
| 2 | Adiado sem nova data | Conta sempre como adiado | usuário |
| 2 | Repostagem | Inclui "Jogo remarcado: palpite de novo, os palpites anteriores não valem" (memória) | usuário |
| 3 | Limite de 5 dias | **Volta**, como na issue. Acima: apaga tudo e reposta. Até 5 dias: "só edita a hora e dia da postagem original e só" | usuário |
| 3 | Exclusão automática (`DELETE` em `jogos` e `palpites`, status 1 ou 2), sem confirmação de um mod | Autorizada, com cópia em `.jsonl` em `data/quack_bet/`, fora do git, com os IDs do Discord | usuário |
| 3 | Nova data sem horário confirmado | Não apaga até o horário ser confirmado | usuário |
| 3 | Jogo remarcado para 2028 | Não tratar: "não pensa nisso. não vai acontecer" | usuário |
| 3 | Texto da issue #29 | Não precisa mudar, porque a regra dos 5 dias voltou | consequência |

## Plano aprovado
**Situação: versão 2, aprovada pelo usuário em 2026-12-28, com as 12 condições do guardião (seção "Impacto nos dados").**

**Resumo**
- **Mudança de até 5 dias:** o jogo e os palpites ficam. O bot só atualiza a data no banco e na postagem original.
- **Mais de 5 dias, com horário confirmado, ou adiado sem data:** o bot guarda uma cópia em arquivo, apaga o jogo e os palpites e edita a mensagem antiga. O jogo é repostado até 5 dias antes da nova data, com horário confirmado.

**Áreas afetadas:** bot. **Precisa de site:** não.

**Regras**
- Contagem em dias de calendário, a partir da data do banco; exatamente 5 mantém. Mesmo dia e antecipação seguem a regra de até 5 dias; antecipação nunca apaga.
- Mudança de até 5 dias é aplicada na primeira detecção, mesmo com horário não confirmado. Se mudar de novo, conta a partir da data gravada.
- No status 2, atualiza a data sem reabrir e sem trocar o ID da ESPN, para continuar igual ao da mensagem de encerramento.
- Mais de 5 dias sem horário confirmado: o banco mantém a data antiga; o jogo fecha quando ela chega e só é apagado depois da confirmação.
- Adiado sem data = confronto só com evento `STATUS_POSTPONED`. É apagado após duas detecções. Se uma data provisória aparecer antes da segunda, a contagem zera e vale a regra da nova data. Se aparecer depois, o jogo é recadastrado e só é postado com horário confirmado.
- Tarde demais = nova data já passou ou está a menos de 1 hora. Só vale acima de 5 dias.
- Consulta que falha não conta nem zera. Consulta boa sem o adiamento zera.
- Sem tratamento de jogos remarcados para outro ano.

**Mudanças (dev-bot)**

| Arquivo | Mudança |
|---|---|
| `src/utils/bancos.py` | Caminho do arquivo da temporada ativa: `data/quack_bet/quack_bet_2027_br_palpites_apagados.jsonl` |
| `src/quack_bet/endpoints_get_jogos.py`, `get_lista_jogos` | Devolve também os confrontos que só têm evento `STATUS_POSTPONED` e marca os que têm dois ou mais eventos não adiados |
| `src/quack_bet/quack_banco.py`, atualização da data | `_atualizar_jogo` passa a aceitar o status 2, sem trocar o ID. `_data_a_gravar` mantém a data antiga nos status 1 e 2 se a nova passar de 5 dias. As proteções atuais do status 1 continuam |
| `src/quack_bet/quack_banco.py`, detecção | Reúne os jogos com status 1 ou 2 que podem ser apagados e guarda em memória a hora da primeira detecção. Apaga se ainda valer numa sincronização pelo menos 20 minutos depois. Dois eventos ativos do confronto impedem a exclusão |
| `src/quack_bet/quack_banco.py`, exclusão | Na transação atual (`BEGIN IMMEDIATE`): confere o limite de 10, grava a cópia, apaga os palpites, apaga o jogo só com status 1 ou 2 e insere o novo, se houver data. Qualquer erro desfaz tudo. O ID novo passa por `_conferir_ids_unicos` |
| `src/quack_bet/quack_banco.py`, retorno e log | `catalogar_novos_jogos` devolve também os apagados. O log traz confronto, datas, status e total de palpites. Avisos de espera ou "tarde demais" saem uma vez por jogo |
| `src/quack_bet/quack_banco.py`, `registrar_resultado` | O `UPDATE` exige o mesmo `id` ainda com status 2. Se nada mudar, devolve erro e ninguém pontua |
| `commands/quack_bet_aposta.py`, `_sincronizar_jogos` | Inclui o status 2 em `embeds_pendentes`, retira dele os jogos apagados e guarda as mensagens a editar e os confrontos remarcados |
| `commands/quack_bet_aposta.py`, mensagem antiga | Edita para "Jogo adiado: os palpites não valem", com a nova data, se houver. Roda na rotina e no `/catalogar_jogos`. Sem mensagem ou permissão, desiste; outro erro, tenta no próximo ciclo |
| `commands/quack_bet_aposta.py`, `montar_embed_jogo` | Inclui "Jogo remarcado: palpite de novo, os palpites anteriores não valem" nos remarcados |

**Fora das áreas dos agentes:** `.gitignore` recebe `data/quack_bet/*.jsonl`, editado pela conversa principal, com o OK do usuário. A última linha (`*.db`) não termina com quebra de linha: inserir uma antes.

**Documentação:** `quack_bet_aposta.md`, `quack_bet.md`, `arquitetura.md`, `CLAUDE.md` e as decisões da #28 em `docs/planejamento_brasileirao_2027.md`.

**Banco:** só `quack_bet_2027_br.db`, sem mudança de schema, migração ou recálculo.
- `UPDATE`: `partida_data` passa a ser atualizada também no status 2.
- `DELETE` automático em `palpites` e `jogos`, só com status 1 ou 2.
- `INSERT` do recadastrado: status 0, sem mensagem, contagens zeradas.
- Cópia: cada linha do `.jsonl` guarda o horário, a linha completa de `jogos` e todos os `(user_id, palpite)`. É gravada em disco antes do `commit`; se falhar, nada é apagado. Pode sobrar um registro de exclusão desfeita.
- Não muda: `usuarios`, pontos e jogos com status 3 ou 4. O status 0 segue como hoje.

**Comandos e tarefas:** nenhum comando novo. `/catalogar_jogos` pode contar como detecção e apagar; a resposta não muda, e recadastrados na mesma sincronização não entram em "novos jogos". `/registrar_resultado` devolve erro se o jogo mudar durante o comando. `src/schedule.py` não muda; exclusão às `:30` ou pelo comando reposta no `:00` seguinte, se já estiver no prazo e com horário confirmado.

**Critérios e testes.** Seguir `docs/como_testar.md`, com banco e `.jsonl` temporários, relógio e ESPN simulados e Discord falso. "Confirmado em duas" = duas detecções seguidas, com pelo menos 20 minutos entre elas.

| # | Caso | Esperado |
|---|---|---|
| 1 | Status 2 com palpites, adiado em 60 dias com horário confirmado, confirmado em duas | Jogo e palpites somem; fica um só jogo, com status 0 e a nova data |
| 2 | Igual ao 1, com o antigo `STATUS_POSTPONED` e outro ID | Mesmo resultado, com o ID novo |
| 3 | Adiado sem data, confirmado em duas; depois a data é publicada | Some e volta uma única vez |
| 4 | Status 1 e status 2 adiados em 2 dias | Data e mensagem mudam na primeira sincronização; palpites e status mantidos |
| 5 | Jogo recadastrado chega a 5 dias da nova data, com horário confirmado | Repostado com a linha de remarcado; aceita novos palpites |
| 6 | Status 3 e 4 com nova data ou `STATUS_POSTPONED` | Jogos, palpites e pontos não mudam |
| 7 | Erro entre o `DELETE` e o `commit` | Tudo volta ao estado anterior |
| 8 | Falha ao editar a mensagem | Banco corrigido e erro no log; erro temporário é tentado de novo |
| 9 | Mudança de exatamente 5 dias e de 6 dias | 5 mantém os palpites; 6 segue para exclusão |
| 10 | Status 2 com data atualizada para o futuro, na rotina das `:00` | Não é repostado nem fechado de novo; aceita `/registrar_resultado` |
| 11 | Mudança no mesmo dia, inclusive a menos de 1 hora do jogo, e antecipação | Atualiza a data; palpites mantidos |
| 12 | Até 5 dias, com horário não confirmado | Atualiza a data |
| 13 | Mais de 5 dias, com horário não confirmado | Data antiga mantida; fecha quando ela chega; apagado só depois da confirmação |
| 14 | Mais de 5 dias, com a nova data já passada ou a menos de 1 hora | Nada é apagado; um só aviso no log |
| 15 | Adiamento visto uma vez e desfeito | Nada é apagado; a contagem zera |
| 16 | "Sem data" na primeira e data distante não confirmada na segunda | Nada é apagado; a contagem zera |
| 17 | Detecção, falha da ESPN, detecção | Apaga na segunda detecção |
| 18 | ESPN falha ou o jogo some da resposta | Nada é apagado |
| 19 | `/catalogar_jogos` duas vezes em menos de 20 minutos | Não apaga |
| 20 | Data antiga chega entre as duas detecções | Fecha e é apagado na seguinte |
| 21 | Mais de 10 exclusões de uma vez | Nenhuma é feita; aviso no log |
| 22 | Dois eventos não adiados, ou confronto repetido no banco | Nada é apagado |
| 23 | `STATUS_POSTPONED` com `state: "post"` | Tratado como adiado sem data |
| 24 | Falha ao gravar a cópia | Nada é apagado |
| 25 | Cópia após a exclusão | Tem o jogo completo e todos os palpites |
| 26 | Depois de cada exclusão | Sem palpites órfãos; `usuarios` idêntico |
| 27 | Jogo apagado que estava em `embeds_pendentes` | Sem erro repetido no log |
| 28 | Jogo repostado e adiado de novo por mais de 5 dias | Apaga e recadastra outra vez |
| 29 | `/registrar_resultado` com o jogo recadastrado no meio | Erro, status 0 mantido e ninguém pontua |
| 30 | `git check-ignore` no `.jsonl` e num `.db` | Os dois ignorados |

**Riscos**
- A ESPN pode errar em duas detecções seguidas. A cópia permite recuperar à mão os palpites já gravados; em jogo com status 1, os palpites são só reações na mensagem antiga.
- Dois adiamentos de 4 dias mantêm os palpites, mesmo somando 8.
- No status 2, a postagem original mostra a nova data sem dizer que os palpites já fecharam. Novas reações não contam.
- Adiado sem data e remarcado logo depois para até 5 dias: os palpites já foram apagados, e o jogo é repostado.
- Resultado registrado antes da exclusão: o jogo passa ao status 3 e não é mais corrigido.
- Acima de 10 jogos adiados, nenhum é apagado enquanto o total não baixar. O log avisa.
- Reinício do bot zera a contagem e perde as edições pendentes e a linha de remarcado.
- Jogo interrompido será tratado como adiado se a ESPN o publicar assim.

## Impacto nos dados
**Veredito do guardião sobre a versão 1: LIBERADO COM CONDIÇÕES** (sem a condição 1, BLOQUEADO). `jogos.id` é `AUTOINCREMENT`; `foreign_keys = 0`, então os palpites precisam de `DELETE` explícito.

Condições para o código:
1. Antes do `commit`, gravar em arquivo persistente a linha completa de `jogos` e todos os `(user_id, palpite)`, fora do git. Se a gravação falhar, nada é apagado. Documentar que pode sobrar registro após um `rollback`.
2. Não usar `iniciado` em evento `STATUS_POSTPONED`: a ESPN devolve `state: "post"` neles.
3. Não apagar se houver dois ou mais eventos não adiados do confronto.
4. Intervalo mínimo de 20 minutos entre as duas detecções.
5. Limite de 10 exclusões por sincronização; acima disso, não apagar nada e avisar no log.
6. Margem de 1 hora só para o que levaria à exclusão; atraso no mesmo dia continua atualizando a data.
7. Reavaliar status, dia e "tarde demais" na segunda detecção, dentro do `BEGIN IMMEDIATE`; o `partida_id` do recadastrado passa por `_conferir_ids_unicos`.
8. Guardar as mensagens a editar antes de escrever no log.

**Veredito sobre a versão 2: LIBERADO COM CONDIÇÕES.** As 8 continuam valendo (7 e 8 atendidas só em parte pelo texto do plano). O `UPDATE` no status 2 não afeta pontos, fechamento nem postagem; o jogo com data futura volta a aparecer em `/proximos_jogos`, sem indicar que os palpites fecharam. Condições novas:

9. Não atualizar a data no status 2 se houver dois eventos não adiados do confronto.
10. No status 2, comparar só a data para decidir se houve mudança: o ID novo da ESPN não pode gerar `UPDATE` e edição a cada sincronização.
11. Acima do limite de 10, cancelar só as exclusões; o restante da sincronização é gravado.
12. A prévia do deploy lista também os jogos com status 2 que mudariam de data, e o backup periódico inclui o `.jsonl`.

| # | Teste a acrescentar | Esperado |
|---|---|---|
| 31 | Status 2 com ID novo e mesma data, em duas sincronizações | Nenhum `UPDATE` e nenhuma edição |
| 32 | Status 2 com dois eventos não adiados | A data não muda |
| 33 | Erro ao escrever o log depois do `commit` | A mensagem antiga ainda é editada |
| 34 | Mais de 10 exclusões junto com um jogo novo | O jogo novo é gravado |

**Antes do deploy:** com o bot parado, backup de todos os `.db` (sem `-journal`, `-wal` ou `-shm` pendentes) e cópia fora do servidor; prévia sem gravar dos jogos que seriam apagados; enviar o código sem `data/` nem `*.db`; backup periódico durante a temporada.

## Design escolhido
Não se aplica: a aparência do site não muda.

## Qualidade (aplicadas / só listadas)
- Q1 (aplicada; é a falha do testador): busca do jogo e montagem do embed fora do `try` em `commands/quack_bet_aposta.py`.
- Q3 (aplicada): tirar de `catalogar_novos_jogos` a atualização da memória, para `_atualizar_memoria`.
- Q2 (só listar): falha ao escrever o log depois do `commit` é ignorada em silêncio (`contextlib.suppress`); trocar por um `print` do erro.

## Arquivos alterados
- `.gitignore` (conversa principal): ignora `data/quack_bet/*.jsonl`
- `src/utils/bancos.py`: `CAMINHO_PALPITES_APAGADOS`
- `src/quack_bet/endpoints_get_jogos.py`: `get_lista_jogos` devolve `(jogos, adiados)`; cada jogo tem a chave `duplicado`
- `src/quack_bet/quack_banco.py`: data nos status 1 e 2, detecção, cópia e exclusão; `catalogar_novos_jogos` devolve `(novos, alterados, apagados)`; `registrar_resultado` exige status 2
- `commands/quack_bet_aposta.py`: edição de datas no status 2, mensagem de adiado e linha de remarcado
- Documentação: `CLAUDE.md`, `README.md`, `.claude/rules/` (`arquitetura.md`, `quack_bet.md`, `quack_bet_aposta.md`, `quack_tierlist.md`, `site.md`), `docs/planejamento_brasileirao_2027.md` e, em `docs/pendencias/`, `comandos-admin-sem-permissao.md` e `jogo-adiado-mostra-dia-antigo.md`

## Testes
**Bateria completa:** casos 1 a 34 passaram, em cópia temporária, com ESPN, relógio e Discord simulados. Também passaram a compilação, a carga dos 12 Cogs, a rotina completa e as páginas do site com jogo apagado e recadastrado. Os bancos do projeto ficaram com o mesmo hash.

**Falha:** em `editar_embeds_pendentes`, um jogo que não existe mais no banco (ou banco travado) interrompe a edição dos outros e deixa o `/catalogar_jogos` sem resposta. Regressão desta execução, corrigida na volta 1.

**Reteste da volta 1 (passou):** a falha (jogo ausente, banco travado e erro ao montar o embed), os casos 1, 4, 5, 7, 8, 14, 15, 17, 19, 21, 27, 31 e 33, a compilação e a carga dos Cogs. Os outros casos não foram repetidos, porque a correção só mexeu na edição de mensagens e na atualização da memória depois do `commit`; consultas, exclusão e cópia não mudaram.

**Não testado:** Discord e ESPN reais, produção (agendador, banco de 2027 e roteiro de deploy). Capturas do site não foram feitas, porque a aparência não mudou.

## Revisão
**Aprovado.** Observações menores, sem impedir o PR:
1. `src/quack_bet/quack_banco.py`, log depois do `commit`: é a Q2, só listada.
2. `src/quack_bet/endpoints_get_jogos.py`, `get_lista_jogos`: um evento adiado malformado, antes ignorado, passaria a abortar a sincronização. Nada é gravado e o erro vai para o log. Não há indício de que a ESPN devolva isso.
3. `.claude/rules/quack_tierlist.md`: frase sem referente, ajustada pelo documentador.

## Fora do escopo
Nenhum achado novo em nenhuma etapa. Pendências próximas, já registradas em `docs/pendencias/` e não resolvidas por esta execução: `jogos-duplicados-se-espn-trocar-id`, `jogo-adiado-mostra-dia-antigo`, `jogo-cancelado-pode-ser-postado`, `arquivamento-pode-ser-desfeito`, `jogo-sem-mensagem-gera-erro-a-cada-ciclo`, `palpites-podem-ser-gravados-em-dobro`, `registrar-resultado-pode-ficar-sem-pontuar`, `fechamento-segura-o-banco`, `comandos-admin-sem-permissao`, `deploy-pode-sobrescrever-bancos`.
