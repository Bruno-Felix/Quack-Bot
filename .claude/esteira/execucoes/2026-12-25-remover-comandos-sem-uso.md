# Remover comandos sem uso: Cartola, aniversário de idols e três da Copa
- Data: 2026-12-25 · Issue: #41 · Branch: Bruno-Felix/remover-comandos-sem-uso-cartola-aniversario-de
- Pedido: apagar `/cartola` (com o alerta automático de fechamento do mercado), `/aniversario_idol`, `/adicionar_pontos_faltantes_copa`, `/jogos_copa` e `/jogos_sem_resultado_copa`, e todo o código que só servia a eles. Código usado por outro comando fica. Sem mudança em banco. Lista completa na issue.
- Rota: bot: `dev-bot` → `guardiao-dados` (diff), `analista-qualidade` e `testador` em paralelo → `documentador` → `revisor` → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, árvore limpa, branch da worktree do Orca, plugins iguais à tabela |
| planejador (rodada 1) | concluída | Afirmações da issue conferidas no código, sem perguntas em aberto |
| ⛔ Entrevista | concluída | Usuário confirmou o assumido, exceto a espera pelo PR #38 |
| Espera do merge do PR #38 | concluída | #38 mergeado em 2026-12-26; branch atualizada por fast-forward até `66e200b` |
| planejador (plano) | concluída | Plano pronto, sem decisão nova; entrou `operacoes-bloqueiam-o-bot.md` |
| guardiao-dados (plano) | concluída | LIBERADO COM CONDIÇÕES |
| ⛔ Plano e dados | concluída | Plano aprovado; remoção de `/adicionar_pontos_faltantes_copa` autorizada pelo usuário |
| dev-bot | concluída | Remoções do plano feitas, sem commit; `py_compile` passou |
| guardiao-dados (diff) | concluída | LIBERADO COM CONDIÇÕES; restam só as do deploy (4 e 5) |
| analista-qualidade | concluída | Nenhuma sugestão |
| testador | concluída | PASSOU em todos os critérios; nenhuma volta de correção |
| documentador | concluída | Docs do plano atualizados; nenhuma pendência resolvida |
| revisor | concluída | APROVADO; um ajuste de redação, já feito pelo documentador |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/43 |
| Pendências | concluída | Usuário escolheu "Agora não": quatro documentadas, uma descartada |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Quando implementar | Só depois do merge do PR #38, para evitar conflito em `schedule.py`, `arquitetura.md` e `CLAUDE.md` | usuário |
| Aviso da remoção | Os comandos somem sem aviso no Discord nem mensagem de "comando removido" | assumida, confirmada pelo usuário |
| Correção de pontos da Copa | Passa a exigir mexer direto no banco | assumida, confirmada pelo usuário |
| Agendador | Perde só o job do Cartola; outros jobs e horários iguais | assumida, confirmada pelo usuário |
| Variáveis de ambiente | `ESPORTES_CHANNEL_ID` fica; só `CARTOLA_REACTIONS_MESSAGE_ID` sai do `.env.example` | assumida, confirmada pelo usuário |
| `src/mentions.py` | Fica como está, mesmo importado e nunca chamado | assumida, confirmada pelo usuário |
| `arquitetura.md` | Saem também o emoji `<:copa:...>` (só do `/jogos_copa`), o trecho do paginador e as menções ao Cog `Cartola` | assumida, confirmada pelo usuário |
| `quack_bet_copa.md` | Saem as seções, a transição do diagrama e os pontos de atenção dos três comandos; ajustar numeração e a referência ao ponto 15 | assumida, confirmada pelo usuário |
| `comandos-admin-sem-permissao.md` | Continua aberta, sem a menção a ajustar pontos da Copa | assumida, confirmada pelo usuário |
| API do Cartola no Quack Bet e IDs de clubes de 2026 | Menções continuam no código e nos docs | assumida, confirmada pelo usuário |
| Registros antigos da esteira | Não mudam; a busca final por referências ignora `.claude/esteira/execucoes/` | assumida, confirmada pelo usuário |

| `operacoes-bloqueiam-o-bot.md` | Tirar "Cartola" da lista de chamadas HTTP; a pendência continua aberta | assumida, nova (vai na aprovação do plano) |

## Plano aprovado
**Situação: aprovado pelo usuário.** Conferido em `66e200b`.

**Áreas afetadas:** bot. **Precisa de site:** não.

### Bot (dev-bot)
| Arquivo | Mudança |
|---|---|
| `commands/cartola.py` | Apagar |
| `src/cartola/` (`cartola.py`, `endpoints_cartola.py`) | Apagar a pasta |
| `commands/aniversario_idol.py` | Apagar |
| `src/aniversario_idol/` (`idols_birthday.py`, `endpoints_idols_birthday.py`) | Apagar a pasta |
| `src/utils/paginator.py` | Apagar |
| `src/schedule.py` | Remover `cartola_cog` e o job `:00` de `call_rodada_cartola` |
| `commands/quack_bet_copa.py` | Remover os métodos `adicionar_pontos_faltantes_copa`, `jogos_sem_resultado_copa` e `jogos_copa`, com seus decorators. Os imports continuam em uso |
| `src/quack_bet_copa/quack_copa_banco.py` | Remover `get_jogos_sem_resultado`, `get_jogos` e `adicionar_pontos_faltantes_copa`. Manter `get_selecao_por_id` e o resto |
| `.env.example` | Remover `CARTOLA_REACTIONS_MESSAGE_ID` |

`requirements.txt`, `main.py`, `src/mentions.py`, `src/quack_bet/endpoints_get_jogos.py` e os arquivos `aniversario_bobo` e `aniversario_alerta` não mudam.

### Docs que acompanham o código (documentador)
| Arquivo | Mudança |
|---|---|
| `.claude/rules/cartola.md`, `.claude/rules/aniversario_idol.md` | Apagar |
| `CLAUDE.md` | Tirar "Cartola" da lista de funcionalidades e `cartola/` da lista de pastas de `src/` |
| `.claude/rules/README.md` | Tirar do índice as linhas dos dois docs e, da linha da Copa, os três comandos |
| `.claude/rules/arquitetura.md` | Tirar o job do Cartola, a seção do paginador, `cartola.py` da seção `mentions.py`, "Cartola" da linha de `ESPORTES_CHANNEL_ID`, `CARTOLA_REACTIONS_MESSAGE_ID`, o emoji `<:copa:...>`, "Cartola" das chamadas HTTP síncronas e "ajustar pontos" dos comandos de admin |
| `.claude/rules/quack_bet_copa.md` | Tirar as três seções e a transição `3 --> 3`. Nos "Pontos de atenção", remover o 8 e o 10, deixar o 6 só com `/copa_meus_palpites` e tirar "ajustar pontos" do 13. Renumerar: a referência ao ponto 15 passa a 13 |
| `docs/pendencias/comandos-admin-sem-permissao.md` | Tirar "ajustar pontos da Copa". `commands/quack_bet_copa.py` continua em "Onde" |
| `docs/pendencias/operacoes-bloqueiam-o-bot.md` | Tirar "Cartola" de "(Cartola, calendário, imagens)" |

O `README.md` da raiz não cita nada do que sai, então não muda.

### Banco, comandos e agendador
- Nenhuma alteração de dados nem de schema. Sai do código a função `adicionar_pontos_faltantes_copa`, que fazia `UPDATE` em `usuarios.pontos` da Copa.
- Copa fica com 7 comandos: `/postar_rodada_copa`, `/registrar_resultado_copa`, `/palpite_copa`, `/meus_palpites`, `/copa_meus_palpites`, `/ranking_copa` e `/ranking_acertos_apostas_copa`.
- Agendador passa de 9 para 8 jobs, com os mesmos horários.

### Como verificar
**Preparação:** copiar o projeto inteiro, com `data/`, para uma pasta temporária e rodar tudo a partir dela, sem `.env`. Carregar os Cogs grava nos bancos (zera tentativas do guess, cria os de 2027), e `src/utils/bancos.py` usa a raiz do próprio código: mudar só o diretório de trabalho não protege os bancos da worktree. Nunca importar nem rodar `main.py`.

| Critério | Verificação |
|---|---|
| Os cinco comandos não aparecem | Num script, criar `commands.Bot` com os mesmos intents, entrar em `async with bot:` sem login e carregar cada `commands/*.py` com `load_extension`. Comparar `bot.tree.get_commands()` com a mesma lista em `66e200b`: a diferença deve ser exatamente os cinco |
| Os Cogs restantes carregam | Os 12 arquivos carregam sem exceção. Usar `SITE_PORT` com porta livre e fechar o bot no fim |
| O agendador inicia sem `Cartola` | Rodar `scheduler_tasks` com bot falso cujo `get_cog` devolve stubs, cancelar após cerca de 2 s e conferir 8 jobs em `schedule.jobs`, sem pedido do Cog `Cartola` |
| O alerta não é mais enviado | `call_rodada_cartola` não existe mais no código nem entre os jobs |
| `/registrar_resultado_copa` funciona | Na cópia, pôr um jogo com palpites em status 2 e sem resultado e chamar o callback com interação falsa: status 3, +3 por acertador e embed com as seleções. Testar também resultado inválido e partida inexistente |
| Outros comandos da Copa | Os 7 registrados. Chamar `/copa_meus_palpites` e `/ranking_copa` com interação falsa |
| Aniversário dos membros | Três comandos registrados. Na cópia, adicionar, listar e remover um aniversário. Chamar `check_aniversarios` com canal falso e um aniversariante de hoje |
| Sem referências | `git grep` por `call_rodada_cartola`, `cartola_cog`, `src.cartola`, `/cartola`, `CARTOLA_REACTIONS`, `aniversario_idol`, `paginator`, `adicionar_pontos_faltantes`, `/jogos_copa`, `jogos_sem_resultado`, `get_jogos_sem_resultado` e `quack_copa_banco.get_jogos`, ignorando `.claude/esteira/execucoes/`, depois do `documentador`. `popular_jogos_copa` é outra função e fica |
| Bancos e schema iguais | Hash dos `.db` da worktree igual antes e depois, e nenhum `CREATE`, `ALTER` ou `DROP` no diff |

Rodar também `python -m py_compile` nos `.py` alterados.

### Riscos
- Arquivos antigos no servidor: o bot carrega todo `.py` de `commands/`. Se o deploy só sobrescrever e deixar `commands/cartola.py` e `commands/aniversario_idol.py` com suas pastas, `/cartola` e `/aniversario_idol` continuam aparecendo. Conferir no deploy se foram apagados.
- O Discord pode demorar a atualizar a lista; usar um comando já removido dá erro.
- Não haverá mais comando para corrigir pontos da Copa. Na cópia local, os 104 jogos têm resultado; a produção não foi conferida.

## Impacto nos dados
**Veredito (plano): LIBERADO COM CONDIÇÕES.** Nenhum dado, schema, pontuação ou nome de banco muda. Sai o único `UPDATE` de ajuste manual de pontos da Copa e duas funções que só faziam `SELECT`.

Condições:
1. **Cópia de teste sem o `.git`** da worktree (ele aponta para o repositório real). Para a lista de comandos de `66e200b`, usar `git archive 66e200b` em outra pasta temporária, com cópia própria de `data/`.
2. **Confirmar o alvo antes de carregar Cogs:** o script para se `bancos.RAIZ_PROJETO` não for a pasta temporária; `PYTHONPATH` não aponta para a worktree; diretório de trabalho na raiz da cópia. O testador segue este roteiro, não o item 2 de `testador.md`.
3. **Conferir os bancos da worktree no fim:** os mesmos 5 arquivos, sem `quack_bet_2027_br.db` nem `quack_bet_2027_br_tierlist.db`. Inícios dos SHA-256: `aniversario_bobo.db` `99b622cce7e0`, `game_guess.db` `59c026521b09`, `quack_bet_2026_br.db` `d4aa4360fe99`, `quack_bet_2026_br_tierlist.db` `8955922da8ab`, `quack_bet_2026_copa.db` `a5fbb0458676`.
4. **Arquivos antigos no servidor (levar ao PR):** se `commands/cartola.py` ou `commands/aniversario_idol.py` ficarem sem suas pastas de `src/`, o `load_extension` falha, os comandos não sincronizam e o agendador não inicia (palpites deixam de ser fechados). No deploy, apagar os dois Cogs e conferir "Schedule Sincronizado!!" no log.
5. **Deploy sem `data/` nem `*.db`.**

Não exige backup, prévia nem migração. Recomendado antes do deploy: rodar `/jogos_sem_resultado_copa` em produção uma última vez.

Autorização explícita: o usuário autorizou o fim da correção de pontos da Copa por comando.
## Design escolhido
Não se aplica: a aparência do site não muda.
## Qualidade (aplicadas / só listadas)
Nenhuma sugestão. A remoção não deixou código órfão.
## Arquivos alterados
- Apagados: `commands/cartola.py`, `src/cartola/`, `commands/aniversario_idol.py`, `src/aniversario_idol/`, `src/utils/paginator.py`
- Editados (só remoções): `src/schedule.py`, `commands/quack_bet_copa.py`, `src/quack_bet_copa/quack_copa_banco.py`, `.env.example`
- Docs apagados: `.claude/rules/cartola.md`, `.claude/rules/aniversario_idol.md`
- Docs editados: `CLAUDE.md`, `.claude/rules/README.md`, `.claude/rules/arquitetura.md`, `.claude/rules/quack_bet_copa.md`, `docs/pendencias/comandos-admin-sem-permissao.md`, `docs/pendencias/operacoes-bloqueiam-o-bot.md`
## Testes
Resultado: PASSOU. Rodados em cópias temporárias sem `.git` e sem `.env`, com interações e canais simulados.
- Comandos: 31 slash antes, 26 depois; sumiram exatamente os cinco. Os 12 Cogs restantes carregam.
- Agendador: 9 jobs antes, 8 depois, mesmos horários; o Cog `Cartola` não é pedido.
- `/registrar_resultado_copa`: status 3 e +3 só para acertadores nos resultados 1, E e 2; registro repetido, resultado inválido e partida inexistente dão erro sem alterar pontos.
- Os outros comandos da Copa responderam; `/postar_rodada_copa` só foi testado com rodada inválida.
- Aniversário dos membros: adicionar, listar, remover e aviso diário funcionam.
- Site: 14 rotas com status 200.
- Bancos da worktree: os mesmos 5 arquivos e hashes.

Não testado: sincronização no Discord real, fechamento de palpites da Copa com reações (não havia jogo a fechar; função sem alteração), servidor e bancos de produção.
## Revisão
APROVADO. Único apontamento, menor: redação da linha 7 de `docs/pendencias/comandos-admin-sem-permissao.md`, corrigida.
## Fora do escopo
### Há mais código sem uso na Copa e em `mentions.py`, fora da pendência de limpeza
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/quack_bet_copa/quack_copa_banco.py` (`buscar_selecoes`, `get_todos_jogos`, `import discord`); `src/mentions.py` (`get_users_by_reaction`), importada em `commands/message.py`; `static/aniversarios.csv`

**O que acontece:** As funções não são chamadas, o import não é usado e o CSV está vazio (0 bytes) e não é citado em nenhum arquivo. Isso já era assim antes desta task.
**Quando acontece:** Ao ler ou alterar esses arquivos.
**Impacto:** Confunde quem mantém o código, sem efeito para os usuários.
**Sugestão:** Acrescentar os itens a `docs/pendencias/codigo-sem-uso.md`. O #38 já entrou e não os incluiu.
- Etapa: planejador
- Destino: documentada em docs/pendencias/codigo-sem-uso.md

### As instruções do testador não protegem os bancos do projeto
- Tipo: risco
- Gravidade: média
- Onde: `.claude/agents/testador.md`, "Roteiro", item 2

**O que acontece:** O texto diz que os bancos são abertos pelo diretório de trabalho e manda rodar os scripts no scratchpad. Mas `src/utils/bancos.py` calcula os caminhos pela raiz do próprio código.
**Quando acontece:** Quando um teste importa os módulos da worktree e chama uma função que grava, mesmo rodando no scratchpad.
**Impacto:** O teste altera os bancos da pasta de onde o código foi importado. Na worktree são cópias; no projeto principal seriam os bancos locais originais.
**Sugestão:** Mandar copiar o projeto inteiro para o scratchpad ou redefinir os caminhos de `bancos` antes do teste. Por ser parte da esteira, a mudança é feita fora da `/nova-feature`.
- Etapa: planejador
- Destino: documentada em docs/pendencias/testador-nao-protege-os-bancos.md

### Registrar um resultado da Copa pode finalizar o jogo sem pontuar ninguém
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_bet_copa/quack_copa_banco.py`, `registrar_resultado_copa` e `pontuar_usuarios_copa`

**O que acontece:** O status 3 é gravado e confirmado antes da pontuação, que usa outra conexão.
**Quando acontece:** Se a segunda etapa falhar, por exemplo com o banco travado ou o bot reiniciado entre as duas.
**Impacto:** O jogo fica finalizado sem pontos e não aceita novo registro. O comando que corrigia isso sai nesta task. Na cópia local não há jogo aguardando resultado.
**Sugestão:** Gravar as duas etapas numa única transação. `docs/pendencias/registrar-resultado-pode-ficar-sem-pontuar.md` não cita a Copa e poderia incluí-la.
- Etapa: guardiao-dados (plano)
- Destino: documentada em docs/pendencias/registrar-resultado-pode-ficar-sem-pontuar.md

### As cópias das oitavas da Copa ainda podem ser postadas e pontuadas
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_bet_copa/quack_copa_banco.py`, `postar_rodada_copa`; jogos 105 a 110

**O que acontece:** Os seis jogos duplicados estão em status 0, na rodada 5, e o comando de postagem os seleciona.
**Quando acontece:** Se alguém usar `/postar_rodada_copa rodada:5`, que não confere permissão.
**Impacto:** Jogos já disputados voltariam ao canal, e registrar o resultado somaria +3 por acertador ao ranking encerrado.
**Sugestão:** Impedir a postagem de jogos com data passada ou encerrar os seis no banco, com backup e aprovação.
- Etapa: guardiao-dados (plano)
- Destino: documentada em docs/pendencias/copias-das-oitavas-podem-ser-postadas.md

### O `CLAUDE.md` diria que a temporada ativa do Quack Bet ainda é 2026
- Tipo: documentação
- Etapa: documentador (pendências)
- Destino: descartada: não procede; o `CLAUDE.md` e o `arquitetura.md` atuais já citam 2027
