# Remover o comando temporário `/sincronizar_rodadas`
- Data: 2026-12-29 · Issue: #64 · Branch: Bruno-Felix/remover-o-comando-temporario-sincronizar_rodadas
- Pedido: apagar o comando temporário `/sincronizar_rodadas` (Cog e lógica em `src/`) e a documentação dele, mantendo a coluna `jogos.rodada`, a exibição da rodada no bot e no site, `rodadas_br_2027.json`, `rodadas_br.py` e `_criar_coluna_rodada`. Sem mudança de banco.
- Rota: bot e docs. `planejador` → `guardiao-dados` (plano) → `dev-bot` → `guardiao-dados` (diff), `analista-qualidade` e `testador` → `documentador` → `revisor` → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Execução nova, árvore limpa, plugins iguais aos da tabela |
| Planejador | concluída | 1 rodada de entrevista e plano |
| Entrevista (usuário) | concluída | "Já subiu" para a #56 |
| Guardião de dados (plano) | concluída | LIBERADO COM CONDIÇÕES |
| Aprovação do plano (usuário) | concluída | Aprovado |
| dev-bot | concluída | Dois arquivos apagados, nada órfão |
| Guardião de dados (diff) | concluída | LIBERADO |
| Analista de qualidade | concluída | 0 sugestões |
| Testador | concluída | PASSOU |
| Documentador | concluída | 7 `.md` editados e 1 apagado; depois, 1 ajuste de texto pedido pelo revisor |
| Revisor | concluída | APROVADO, com 1 ajuste menor |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/67 |
| Pendências | concluída | Usuário preferiu não conversar agora; 1 documentada, 2 já existiam |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| A #56 (PR #63) já está em produção? | Já subiu: marcar o roteiro de deploy das #56 e #60 como concluído e resumir, mantendo o aviso de copiar e restaurar os dois bancos juntos e o caminho de volta | usuário |
| Áreas | Bot e docs; o código do site não muda | assumida |
| `CLAUDE.md`, `arquitetura.md`, `quack_bet_aposta.md` e pendência de permissões | Só sai a menção ao comando; a pendência continua aberta | assumida |
| "Rodada do jogo" em `quack_bet_aposta.md` | Jogos antigos já preenchidos em produção, sem citar o comando | assumida |
| `site.md`, ponto de atenção 17 | Continua; as telas só divergem se houver jogo sem rodada no banco | assumida |
| Nota no planejamento | Rodadas gravadas e conferidas em 28/12/2026, comando removido, aviso sobre backup antigo, lógica no git (PR #61) | assumida |
| Registros de execuções antigas | Não mudam | assumida |
| Deploy | Do usuário; o PR lista os passos | assumida |

## Plano aprovado
**Bot (`dev-bot`):** apagar `commands/sincronizar_rodadas.py` e `src/quack_bet/sincronizar_rodadas.py`. Nenhum outro `.py` muda.

**Docs (`documentador`):**

| Arquivo | Mudança |
|---|---|
| `.claude/rules/sincronizar_rodadas.md` | Apagar |
| `.claude/rules/README.md` | Tirar a linha do índice |
| `CLAUDE.md` | Tirar o comando do passo 1 "Sincronizar", do parágrafo da trava e das exceções de permissão |
| `.claude/rules/arquitetura.md` | Tirar `sincronizar_rodadas.py` da linha do emoji `<:brasileirao:...>` e o comando do ponto sobre permissões |
| `.claude/rules/quack_bet_aposta.md` | Linha 77: jogos anteriores à coluna já preenchidos em produção. Tirar o comando do parágrafo da trava e dos pontos de atenção 7 e 10 |
| `.claude/rules/site.md` | Segunda frase do ponto 17: se um jogo estiver sem rodada no banco, a página do time a mostra e `/jogos` não |
| `docs/pendencias/comandos-admin-sem-permissao.md` | Tirar o comando da frase sobre quem confere o cargo |
| `docs/planejamento_brasileirao_2027.md`, "Rodada dos jogos (issue #60)" | Trocar a frase sobre o comando pela nota decidida e tirar o link para o documento apagado |
| `docs/planejamento_brasileirao_2027.md`, "Roteiro de deploy das issues #56 e #60" | Marcar com ✅ e trocar os 8 passos e o parágrafo sobre bancos inexistentes por um resumo curto, com o aviso dos dois bancos juntos e o caminho de volta |

O nome do comando só pode aparecer na nota do planejamento e nos registros de execução.

**Como verificar (sempre em cópia, sem importar `main.py`):**
1. `python -m compileall commands src`.
2. Script de `docs/como_testar.md`: Cogs carregam, sem `sincronizar_rodadas` entre os comandos, páginas 200, hashes dos bancos iguais.
3. Rodada em `/jogos`, na página de um time e no texto de `/proximos_jogos`.
4. Na cópia do banco, apagar um jogo, simular a ESPN e chamar `quack_banco.catalogar_novos_jogos()`: ele volta com a rodada e os outros 379 ficam iguais.
5. Rodadas dos 380 jogos iguais às do JSON, 10 por rodada.
6. `git grep -n -i "sincronizar_rodadas"`: só a nota do planejamento e `.claude/esteira/execucoes/`.
7. Nenhum link para o documento apagado.

## Impacto nos dados
Veredito do plano: LIBERADO COM CONDIÇÕES. Nenhuma mudança de dados, schema ou pontuação; nada a autorizar.

1. Testar só em cópia do projeto inteiro (`bancos.RAIZ_PROJETO` na cópia), com hash dos bancos originais antes e depois.
2. Na ESPN simulada, `quack_banco.get_lista_jogos` devolve os 380 jogos com os mesmos `partida_id` e `partida_data`.
3. Comparar todas as colunas dos 379 jogos restantes. O reinserido volta com `jogos.id` novo, o que é esperado.
4. Diff sem `.db`, `.jsonl` nem mudança em outro `.py`.
5. No resumo do roteiro das #56 e #60, manter: backup e restauração dos dois bancos juntos com o bot parado; envio sem a `data/` da raiz e com `src/data/`; caminho de volta, com o aviso de que o código antigo sobrescreve os placares registrados à mão.
6. Registrar que restaurar um backup sem rodadas deixa os jogos sem rodada, e que a sincronização nunca preenche a de jogo existente.
7. Deploy: bot parado, sem `-journal`, `-wal` ou `-shm`; copiar `quack_bet_2027_br.db`, `quack_bet_2027_br_tierlist.db` e, se existir, `quack_bet_2027_br_palpites_apagados.jsonl`.
8. Deploy: apagar os dois `.py` do servidor antes de ligar, sem deixar só um.
9. Ao ligar: "Schedule Sincronizado!!", comandos sem `sincronizar_rodadas`, sem `[rodadas] AVISO` nem `[bancos] AVISO`, e rodadas em `/jogos`.

## Design escolhido
Não se aplica.

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão.

## Arquivos alterados
- Apagados: `commands/sincronizar_rodadas.py`, `src/quack_bet/sincronizar_rodadas.py`, `.claude/rules/sincronizar_rodadas.md`
- Editados: `CLAUDE.md`, `README.md`, `arquitetura.md`, `quack_bet_aposta.md` e `site.md` em `.claude/rules/`, `docs/pendencias/comandos-admin-sem-permissao.md`, `docs/planejamento_brasileirao_2027.md`

## Testes
Tudo em cópia do projeto, sem importar `main.py`. Resultado: PASSOU.

| Teste | Evidência |
|---|---|
| Compilação | `compileall` sem erro; nenhum `.py` cita o comando |
| Carga dos Cogs | 12 de 12, 20 comandos slash, sem `sincronizar_rodadas` |
| Páginas do site | 200 em 15 endereços |
| Rodada nas telas | `/jogos` (380 linhas), página do time (38), `/jogo/{id}` e `/proximos_jogos` (15 de 15 campos) |
| Recadastro de jogo apagado | Voltou com a rodada 34; os outros 379 idênticos nas 12 colunas |
| Rodadas contra o JSON | 380 jogos, 0 divergências, 10 por rodada |
| Resíduos | `git status` e hash dos 6 bancos iguais antes e depois |

**Observação:** a worktree não tem `quack_bet_2027_br_tierlist.db`. O bot criou um vazio na cópia e a página do time deu 404 na primeira execução. Com as 380 partidas gravadas na cópia, tudo foi repetido e passou.

**Não testado:** Discord real (sincronização dos comandos, mensagens, permissões), ESPN real e agendador, jogos com palpites ou status 1 a 4, bancos de produção, deploy e telas no navegador.

Diff: guardião LIBERADO, sem mudança de dados. As condições 7 a 9 (deploy) vão no PR.

## Revisão
APROVADO. Ajuste menor: a nota do planejamento dizia que as rodadas foram conferidas em produção, mas foi numa cópia do banco. Corrigido pelo `documentador`; por ser só texto, nada foi retestado.

## Fora do escopo
### Os pontos de atenção do `site.md` estão com a numeração fora de ordem
- Tipo: documentação
- Gravidade: baixa
- Onde: `.claude/rules/site.md`, "Pontos de atenção"

**O que acontece:** o item 17 aparece antes do item 15.
- Etapa: planejador
- Destino: já está em `docs/pendencias/documentacao-desatualizada.md`

### O planejamento ainda trata a virada para 2027 como não publicada
- Tipo: documentação
- Gravidade: baixa
- Onde: `docs/planejamento_brasileirao_2027.md`, "Virada de temporada (obrigatório)" e o "Roteiro de deploy" da seção "Jogos adiados (issue #29)"

**O que acontece:** o texto diz "Código pronto (issue #28): `TEMPORADA_QUACK_BET = 2027`, falta o deploy", e os roteiros da virada e da #29 aparecem como passos a fazer. As #56 e #60 já estão em produção e foram feitas sobre esse código, então ele também deve ter subido.
**Quando acontece:** ao consultar o documento para saber o que falta publicar.
**Impacto:** alguém pode seguir um roteiro vencido. Um dos passos manda confirmar que `quack_bet_2027_br.db` ainda não existe em produção, mas ele já existe e tem os 380 jogos.
**Sugestão:** confirmar com o usuário, marcar os dois roteiros como concluídos e manter os avisos de backup e o caminho de volta. Pode entrar na pendência `documentacao-desatualizada.md`, que já cita a seção da virada, mas não este ponto.
- Etapa: planejador
- Destino: documentada em `docs/pendencias/documentacao-desatualizada.md`

### Um Cog que falha ao carregar impede o bot inteiro de funcionar
- Tipo: risco
- Gravidade: média
- Onde: `main.py`, `load_commands` e `on_ready`

**O que acontece:** a primeira exceção em `load_extension` interrompe a carga dos demais Cogs, o `tree.sync()` e o início do agendador. O log só recebe o `print` do erro.
**Quando acontece:** quando qualquer `.py` de `commands/` falha ao importar, como um Cog antigo esquecido no servidor sem o módulo de `src/`.
**Impacto:** o bot fica online, mas não posta nem fecha palpites e não registra resultados. O roteiro da virada já avisa desse risco, mas o código não o trata.
**Sugestão:** tratar o erro por Cog, registrar qual falhou e seguir com os demais. Decidir se a falta de um Cog essencial deve impedir o start.
- Etapa: guardiao-dados (plano)
- Destino: já está em `docs/pendencias/cog-com-erro-para-o-bot.md`
