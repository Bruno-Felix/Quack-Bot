# Atualizar a documentação: README, deploy, testes e esteira
- Data: 2026-12-26 · Issue: #46 · Branch: Bruno-Felix/atualizar-a-documentacao-readme-deploy-testes-e
- Pedido: issue #46 (https://github.com/Bruno-Felix/Quack-Bot/issues/46)
- Rota: `documentador` → `testador` (pedido pelo usuário na entrevista) → `revisor` → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | PR #45 mergeado pelo usuário (`eee717b`) antes do início, como a issue pede; branch atualizada com a `develop`. Plugins iguais à tabela |
| Entrevista (usuário) | concluída | 1 rodada, 4 respostas |
| Plano (planejador) | concluída | Áreas: só docs |
| ⛔ Plano (usuário) | concluída | Aprovado sem ajustes |
| Documentação (documentador) | concluída | 10 arquivos `.md`. Uma diferença do plano: no roteiro de deploy, a falta de "Schedule Sincronizado!!" só indica Cog com erro se a lista não terminar com a linha de traços, porque o `bot.tree.sync()` também pode falhar |
| Testes (testador) | concluída | Passou em todos os critérios verificáveis, na primeira execução do script |
| Revisão (revisor) | concluída | Aprovado; 1 ajuste menor de texto, aplicado pelo `documentador` |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/47 |
| Pendências (usuário) | concluída | "Agora não": as 3 foram documentadas em `docs/pendencias/` |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Comandos no README | Só os dos membros, agrupados por funcionalidade, com uma linha sobre a operação e link para `.claude/rules/README.md` | usuário |
| Link do site no README | Sem o endereço; descreve o site e aponta para `site.md` | usuário |
| Conferência do `docs/como_testar.md` | O guia traz um script pronto; o `testador` o executa numa cópia temporária antes do `revisor` | usuário |
| PR recusado com a conversa encerrada | `claude --resume` na mesma worktree; se não der, `/nova-feature <correção em texto, citando o PR>` ali, avisando que esse caminho não foi testado | usuário |
| Reações no README | Só as que funcionam: "Maluca" e "Quack" saem, ` fran ` fica de fora | assumida |
| Links sociais no README | Texto atual, com o Reddit acrescentado | assumida |
| Resto do README | Não muda | assumida |
| Cog que falha | `arquitetura.md` também explica como achar o culpado pelo log (último nome listado) | assumida |
| Deploy de 2027 | Ainda não feito; passos entram na ordem do roteiro atual | assumida |
| Limpeza do servidor | Com o bot parado, conferir e apagar os arquivos da #41 que restarem | assumida |
| Sobras da #44 no servidor | Fora do passo, não impedem o bot de subir | assumida |
| Banco da Copa | Backup de todos os `.db` continua, com cópia da Copa guardada fora do servidor | assumida |
| Avisos do log | `[postagem]` a cada `:00` por jogo sem horário confirmado; `[espn]` a cada sincronização com confronto repetido | assumida |
| `como_testar.md` x `testador.md` | O guia avisa que vale no lugar do roteiro do agente; agente não muda e a pendência continua aberta | assumida |
| Worktree que não inicia | "Sem causa conhecida", com o contorno de enviar `/nova-feature <nº>` | assumida |
| Pendências | Apagar `roteiro-da-virada-sem-dois-avisos.md`; tirar o README de `documentacao-desatualizada.md` e a parte do doc de `proximos-jogos-sem-fuso.md` | assumida |

## Plano aprovado
Resumo; os textos completos aprovados são os que estão nos próprios arquivos.

1. `README.md`: reescrever "Funcionalidades" com os comandos dos membros, por funcionalidade. O resto não muda.
2. `.claude/rules/arquitetura.md`: um Cog que falha interrompe a carga, a sincronização e o agendador; o último nome listado no log é o culpado.
3. `.claude/rules/quack_bet.md`: em servidor UTC, os jogos somem de `/proximos_jogos` 3 horas antes de começar.
4. `docs/planejamento_brasileirao_2027.md`, roteiro de deploy: parar e fazer backup, guardar a cópia da Copa fora do servidor, conferir que o banco de 2027 não existe, apagar os arquivos da #41, enviar, ligar, conferir "Schedule Sincronizado!!" e os avisos `[postagem]` e `[espn]`.
5. `docs/como_testar.md` (novo): cuidados, script que carrega os Cogs e abre o site numa cópia temporária, o que confere e o que fica sem testar.
6. `.claude/rules/README.md`: seção "Situações sem fluxo próprio" (PR recusado e worktree que não inicia) e link do guia em "Rodando".
7. `.claude/rules/quack_bet_aposta.md`: risco da reação que falha aceito em 25/12/2026.
8. `.claude/rules/quack_tierlist.md`: como obter o ID de um emoji.
9. Pendências: tirar as partes resolvidas de `documentacao-desatualizada.md` e `proximos-jogos-sem-fuso.md`; remover `roteiro-da-virada-sem-dois-avisos.md`.

O `testador` extrai o script do guia sem alterações, roda contra a worktree e confere os critérios de aceitação.

## Impacto nos dados
Nenhum. `guardiao-dados` fora da rota (só docs).

## Design escolhido
Não se aplica.

## Qualidade (aplicadas / só listadas)
Fora da rota. Observação do `testador`, não aplicada: com a saída redirecionada, a linha `Cópia: ...` do script aparece quase no fim; `flush=True` nesse `print` resolve.

## Arquivos alterados
- `README.md`
- `.claude/rules/README.md`, `arquitetura.md`, `quack_bet.md`, `quack_bet_aposta.md`, `quack_tierlist.md`
- `docs/planejamento_brasileirao_2027.md`
- `docs/como_testar.md` (novo)
- `docs/pendencias/documentacao-desatualizada.md`, `proximos-jogos-sem-fuso.md`
- `docs/pendencias/roteiro-da-virada-sem-dois-avisos.md` (removido)

## Testes
- Script do guia, extraído sem alterações, contra a worktree: 12 Cogs, 20 comandos slash e 2 de prefixo, 8 páginas com 200, `RESULTADO: PASSOU`. Com `--abrir-site`, telas abertas no Playwright.
- Hashes dos 5 bancos iguais, conferidos também por fora do script; cópia temporária apagada.
- O script detecta falha: Cog com import inválido e banco criado no projeto de origem terminam em `RESULTADO: FALHOU`.
- `load_commands` e `on_ready` extraídos do `main.py`: o último nome listado é o Cog que falhou, sem sincronização nem agendador.
- Comandos do README, fuso, roteiro de deploy, links e citações às #41 e #44 conferidos contra o código.
- **Não testado:** Discord, servidor em UTC, ESPN, agendador, bancos de produção, o roteiro de deploy na prática, `claude --resume` e o caminho alternativo do PR recusado, e o método do ID de emoji.

## Revisão
Aprovado, sem problemas bloqueantes. Um ajuste menor pedido ao `documentador`: no roteiro de deploy, o passo do `[espn] AVISO` mandava comparar a data em `/listar_jogos`, que mostra só 20 jogos; passa a usar o site.

## Fora do escopo

### `/listar_jogos` mostra só os 20 primeiros jogos, sem avisar que há mais
- Tipo: melhoria
- Gravidade: baixa
- Onde: `commands/quack_bet_aposta.py`, `listar_jogos` (`for jogo in jogos[:20]`)
- Etapa: revisor
- Destino: documentada em docs/pendencias/listar-jogos-corta-em-20-sem-avisar.md

**O que acontece:** o comando lista os 20 jogos mais antigos do status e não informa que cortou o resto.
**Quando acontece:** em qualquer status com mais de 20 jogos, como o status 0 com os 380 jogos de 2027 catalogados.
**Impacto:** quem opera o bot não encontra os jogos mais distantes e pode achar que não foram cadastrados.
**Sugestão:** mostrar o total e paginar, ou aceitar um filtro por `partida_id` ou clube.

### A descrição do `/calendario_kpop` no Discord diz "do dia", mas o comando mostra o mês
- Tipo: bug
- Gravidade: baixa
- Onde: `commands/music.py`, decorador de `calendario_kpop`
- Etapa: testador
- Destino: documentada em docs/pendencias/calendario-kpop-descricao-errada.md

**O que acontece:** a descrição é "Veja os lançamentos de kpop do dia", mas o comando chama `get_month_kpop_calendar` e responde "Todos os lançamentos do Mes".
**Quando acontece:** sempre que o comando aparece na lista do Discord.
**Impacto:** os membros esperam os lançamentos do dia. O README novo está correto ("do mês").
**Sugestão:** ajustar a descrição do comando.

### Um Cog com erro impede o bot inteiro de funcionar
- Tipo: risco
- Gravidade: média
- Onde: `main.py`, `load_commands` e `on_ready`
- Etapa: planejador
- Destino: documentada em docs/pendencias/cog-com-erro-para-o-bot.md

**O que acontece:** a primeira exceção ao carregar um Cog interrompe a carga dos demais, a sincronização dos comandos e o início do agendador. O processo continua ligado, e o log mostra só a mensagem do erro, sem o traceback.
**Quando acontece:** quando qualquer arquivo de `commands/` falha ao carregar, por exemplo por import inexistente ou JSON inválido.
**Impacto:** os palpites não são postados nem fechados, embora o bot apareça online. Esta task documenta o comportamento, mas não o corrige.
**Sugestão:** tratar o erro por Cog, registrar nome e traceback e continuar com os demais.
