# Usar só QUACK_BOT_CHANNEL_ID no lugar de ESPORTES_CHANNEL_ID
- Data: 2026-12-28 · Issue: #57 · Branch: Bruno-Felix/usar-so-quack_bot_channel_id-no-lugar-de-esporte
- Pedido: usar só `QUACK_BOT_CHANNEL_ID` em todo o sistema, no lugar de `ESPORTES_CHANNEL_ID` e do ID fixo `1374763664305029212` em `quack_banco.processar_palpites`. Sem impacto nos bancos nem nos comandos. Fazer antes da #56.
- Rota: bot — `guardiao-dados` (plano) → `dev-bot` → `guardiao-dados` (diff), `analista-qualidade` e `testador` → `documentador` → `revisor` → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, árvore limpa, plugins iguais à tabela |
| Entrevista (usuário) | concluída | 1 rodada, sem perguntas; entendimento e assumidos confirmados |
| Plano (planejador) | concluída | Só bot e docs |
| Dados: plano (guardiao-dados) | concluída | LIBERADO COM CONDIÇÕES (6) |
| Aprovação do plano (usuário) | concluída | Aprovado, com as 6 condições |
| Desenvolvimento (dev-bot) | concluída | 3 arquivos do bot, mais o `.env.example` pela conversa principal |
| Dados: diff (guardiao-dados) | concluída | LIBERADO; condições 1 a 3 atendidas, 4 a 6 para o deploy |
| Qualidade (analista-qualidade) | concluída | 0 sugestões |
| Testes (testador) | concluída | PASSOU, sem falhas |
| Documentação (documentador) | concluída | 7 arquivos; nenhuma pendência resolvida |
| Revisão (revisor) | concluída | APROVADO, sem problemas |
| PR | concluída | #58, para a `develop` |
| Pendências (usuário) | concluída | As 2 documentadas, sem conversa agora |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Entendimento do pedido | Confirmado; ID de canal não encontrado faz o jogo não fechar e ser tentado a cada ciclo | usuário |
| Variável ausente ou inválida | Sem valor padrão, validação ou aviso novo ao iniciar | assumida, confirmada |
| Variável antiga | Ignorada, sem servir de reserva | assumida, confirmada |
| Texto do erro no log | "Canal do Quack Bot não encontrado." | assumida, confirmada |
| Docs | "canal de esportes" vira "canal do Quack Bot"; ID sai da tabela de IDs fixos; avisos de canais diferentes saem; `music.md` corrigido | assumida, confirmada |
| Pendência da tierlist | Só troca o nome da variável; continua aberta | assumida, confirmada |
| `.env.example` | A conversa principal remove a linha | assumida, confirmada |
| Square Cloud | O usuário confere antes do deploy; lembrete no PR | assumida, confirmada |

## Plano aprovado
Áreas afetadas: bot. Precisa de site: não.

**Bot (dev-bot)**
- `commands/quack_bet_aposta.py`: trocar a constante por `QUACK_BOT_CHANNEL_ID = os.getenv('QUACK_BOT_CHANNEL_ID')` e usá-la em `editar_embeds_pendentes`, `postar_jogos` e `fechar_palpites`.
- `src/quack_bet/quack_banco.py`: trocar a constante do topo (sem uso) e usá-la em `ler_palpites_mensagem` (no lugar do `os.getenv` local) e em `processar_palpites` (`int(QUACK_BOT_CHANNEL_ID)` no lugar do ID fixo). Texto do erro: "Canal do Quack Bot não encontrado.".
- `commands/quack_tierlist.py`: trocar a constante e o uso em `tierlist_abrir`, mantendo a condição que pula o aviso se ela estiver vazia.

**Conversa principal**
- `.env.example`: remover `ESPORTES_CHANNEL_ID` e a linha em branco que sobra.

**Docs (documentador)**
- `CLAUDE.md`: variável em "Rodando"; "canal do Quack Bot" no passo Postar; tirar `processar_palpites` do exemplo de IDs fixos.
- `.claude/rules/arquitetura.md`: remover a linha de `ESPORTES_CHANNEL_ID` e a do ID fixo; `QUACK_BOT_CHANNEL_ID` obrigatória para o Quack Bet, com os usos (Quack Bet, palpites abertos no site, aviso da tierlist e `hoje_diario`).
- `.claude/rules/quack_bet_aposta.md`: trocar a variável no cabeçalho, na edição, na postagem, no fechamento e em `ler_palpites_mensagem`; tirar o canal fixo; remover o ponto de atenção 8 e renumerar.
- `.claude/rules/quack_tierlist.md`: trocar a variável na linha de `/tierlist_abrir`.
- `.claude/rules/site.md`: trocar a variável em "Acesso aos dados" e remover o ponto de atenção 10, sem reordenar os outros.
- `.claude/rules/music.md`: a variável deixa de ser "só para a rotina desativada".
- `docs/pendencias/tierlist-comandos-sem-tratamento-de-erro.md`: trocar o nome da variável.

**Banco, comandos e tarefas agendadas:** nenhuma mudança.

**Como verificar** (cópia temporária, sem importar `main.py`, variável definida antes de importar os módulos)
1. `git grep ESPORTES_CHANNEL_ID` só em `.claude/esteira/execucoes/`; `git grep 1374763664305029212 -- '*.py'` vazio. Repetir a primeira depois do documentador.
2. `QUACK_BOT_CHANNEL_ID=111` e `ESPORTES_CHANNEL_ID=222`: todos os pontos pedem o 111.
3. Só com `QUACK_BOT_CHANNEL_ID`: tudo funciona.
4. Fechamento com reações falsas grava palpites, vai para status 2 e gera o aviso.
5. Variável vazia: postagem e fechamento com erro no log e sem mudar status; `ler_palpites_mensagem` lança o novo erro; `/tierlist_abrir` abre sem aviso.
6. Canal inexistente: o jogo não fecha e nada é gravado.
7. Site: página de jogo aberto responde 200, com palpites lidos e com o aviso de falha.

**Riscos:** deploy sem a variável para a postagem e o fechamento; ID errado deixa o jogo aberto, com reações tardias contando; fazer o merge antes da #56.

## Impacto nos dados
Veredito do plano: **LIBERADO COM CONDIÇÕES**. Sem mudança de schema, SQL, pontuação ou nome de banco; nenhuma autorização de dados necessária.

Risco a mais: com o ID de outro canal válido, os jogos postados não fecham e os novos vão para o canal errado (com `message_id` gravado). Coberto pela condição 4, com ciência do usuário na aprovação.

Condições:
1. Em `processar_palpites`, `int(QUACK_BOT_CHANNEL_ID)` antes de `get_db_connection()`.
2. Não alterar SQL, `_fechar_jogo`, `atualizar_message_id` nem os status.
3. Manter o tratamento de canal `None`: sem leitura das reações, o jogo não vai para status 2.
4. Antes do deploy, conferir que `QUACK_BOT_CHANNEL_ID` na Square Cloud é exatamente `1374763664305029212` e igual ao `ESPORTES_CHANNEL_ID` de lá.
5. Se forem diferentes, não fazer o deploy antes de decidir o que fazer com os jogos em status 1.
6. Só remover `ESPORTES_CHANNEL_ID` da Square Cloud depois de confirmar uma postagem e um fechamento.

## Design escolhido
Não se aplica (nenhuma tela muda).

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão.

## Arquivos alterados
- `commands/quack_bet_aposta.py`, `commands/quack_tierlist.py`, `src/quack_bet/quack_banco.py` (dev-bot)
- `.env.example` (conversa principal)
- `CLAUDE.md`, `.claude/rules/` (`arquitetura.md`, `music.md`, `quack_bet_aposta.md`, `quack_tierlist.md`, `site.md`) e `docs/pendencias/tierlist-comandos-sem-tratamento-de-erro.md` (documentador)
## Testes
Resultado: **PASSOU**, em cópia temporária, com Discord falso, ESPN substituída e bancos 2027 fictícios.
- Buscas: sem o ID fixo em `*.py` e sem `ESPORTES_CHANNEL_ID` fora dos `.md`.
- Com as duas variáveis diferentes, e só com a nova: todos os pontos pedem o canal de `QUACK_BOT_CHANNEL_ID`.
- Fechamento com reações falsas: palpites gravados, status 2 e aviso enviado.
- Variável vazia ou ausente e canal inexistente: erro no log, status e palpites sem mudança; a votação da tierlist abre sem aviso.
- Site: página e API de jogo aberto com 200, com palpites lidos e com o aviso de falha.
- Antes e depois, com o mesmo ID: mesmos canais, envios, status e palpites.
- Regressão de `docs/como_testar.md`: passou.

Não testado: Discord real, valor da variável na Square Cloud, sincronização com a ESPN, bancos de produção e o aviso diário de `commands/music.py` (não alterado).
## Revisão
APROVADO, sem voltas de correção. Escopo, bugs, dados, regras do projeto e documentação conferidos.

## Fora do escopo

### O bot não avisa ao iniciar se o canal está sem configuração
- Tipo: melhoria
- Gravidade: média
- Onde: `commands/quack_bet_aposta.py`, `postar_jogos` e `fechar_palpites`; `commands/quack_tierlist.py`, `tierlist_abrir`

**O que acontece:** O bot inicia normalmente com a variável do canal ausente, inválida ou apontando para um canal inexistente. O Quack Bet só mostra erros genéricos no log, e a tierlist não mostra nada quando a variável está vazia ou o canal não existe.
**Quando acontece:** Em um deploy sem a variável ou com o valor errado.
**Impacto:** Jogos deixam de ser postados e fechados até alguém ler o log.
**Sugestão:** Conferir o canal ao iniciar e imprimir um aviso claro, no estilo de `[bancos] AVISO`.
- Etapa: planejador
- Destino: documentada em docs/pendencias/canal-sem-configuracao-nao-avisa.md

### Há código comentado de uma thread antiga no fechamento de palpites
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `commands/quack_bet_aposta.py`, `fechar_palpites`

**O que acontece:** Dois trechos desativados citam a thread `1466162540244631776` e o envio do aviso para ela.
**Quando acontece:** Ao ler ou alterar a função.
**Impacto:** Sugere um segundo canal que não é usado. Não afeta o bot.
**Sugestão:** Remover numa limpeza, junto com `docs/pendencias/codigo-sem-uso.md`.
- Etapa: planejador
- Destino: documentada em docs/pendencias/codigo-sem-uso.md
