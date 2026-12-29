# Criar o ranking Tierlist, com os acertos somados de todas as votações
- Data: 2026-12-28 · Issue: #55 · Branch: Bruno-Felix/criar-o-ranking-tierlist-com-os-acertos-somados
- Pedido: criar o ranking Tierlist (acertos de tier somados por ciclo e, no fim da temporada, o início x fim), ao lado de Acertos e Pontos, no site, na API e no `/ranking_quack_bet`. Texto completo na issue #55.
- Rota: bot e site, com design: designer-site → dev-bot → dev-site → guardiao-dados, analista-qualidade e testador → documentador → revisor → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, árvore limpa, plugins conferidos |
| Entrevista e plano (planejador) | concluída | 2 rodadas; plano proposto |
| Impacto nos dados (guardiao-dados, plano) | concluída | LIBERADO COM CONDIÇÕES |
| ⛔ Aprovação do plano | concluída | Aprovado pelo usuário |
| Design (designer-site) | concluída | 3 opções especificadas. Sem artefatos publicados (ferramentas ausentes na sessão); o orquestrador gerou as maquetes em HTML local (`ranking-tierlist-opcao-{a,b,c}-55.html`, na pasta de visuais do chat do Orca) e as conferiu no navegador |
| ⛔ Escolha do design | concluída | Opção B com alterações do usuário (`ranking-tierlist-opcao-b2-55.html`), aprovada |
| Desenvolvimento do bot (dev-bot) | concluída | 8 arquivos; verificado numa cópia temporária |
| Desenvolvimento do site (dev-site) | concluída | 5 arquivos; verificado numa cópia temporária |
| Conferência de dados (guardiao-dados, diff) | concluída | LIBERADO, sem reprovações |
| Qualidade (analista-qualidade) | concluída | 5 sugestões: Q1 a Q3 aplicar, Q4 e Q5 só listar |
| Testes (testador) | pulada | Interrompida a pedido do usuário ("pula"), sem resultado |
| Correções de qualidade (dev-bot e dev-site) | concluída | Q1 a Q3 aplicadas; saída idêntica à anterior |
| Documentação (documentador) | concluída | 7 arquivos; interrompida pelo limite de uso e retomada |
| Revisão (revisor) | concluída | APROVADO, com 2 ressalvas menores |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/65 |
| Conflito com a `develop` (#60) | concluída | Com o OK do usuário, a `develop` foi trazida para a branch e os 4 arquivos em conflito mantiveram os dois lados. Testado numa cópia: 13 Cogs, 12 páginas, ranking em andamento e encerrado igual no comando e na API, `/proximos_jogos` e bancos do projeto com o mesmo hash |
| Conflito com a `develop` (#56) | concluída | A `develop` foi trazida de novo e os 4 arquivos em conflito (`quack_banco.py`, `CLAUDE.md`, `arquitetura.md`, `quack_tierlist.md`) mantiveram os dois lados. Os docs do ranking foram atualizados para o registro por placar. Testado numa cópia: 13 Cogs, 9 páginas, temporada inteira registrada por `resultados.registrar` (com ID negativo e confronto repetido na projeção), ranking igual no comando e na API em andamento, encerrado e com placar faltando, e bancos do projeto com o mesmo hash |
| Pendências | concluída | 5 já tratadas ou explicadas; 5 documentadas em `docs/pendencias/` (o usuário não quis discuti-las agora) |

## Decisões da entrevista
Rodada 1:

| Decisão | Escolha | Origem |
|---|---|---|
| Quando a temporada encerra | "380 jogos com resultados o[u] arquivados" (resposta livre, no lugar das opções oferecidas) | usuário |
| Desempate de quem não votou no ciclo | Erro máximo, 40, também no início x fim | usuário |
| Ciclo que terminou antes de os 20 times jogarem | Não conta: "sem tabela", fora do total e do máximo; a primeira votação segue valendo no início x fim | usuário |

Assumido na rodada 1 (mostrado ao usuário, sem correções até aqui):
- Tabela do fim do ciclo: mesma regra da marca amarela (jogos com placar iniciados pelo menos 2h30 antes do fechamento da votação seguinte). Placar atrasado de jogo anterior ao corte ainda pode mudar um ciclo terminado.
- Desempate por menor erro em todas as posições; empate total divide a posição (1, 2, 2, 4), em ordem alfabética. O erro do início x fim só entra no desempate do total com a temporada encerrada.
- Entra quem votou em pelo menos uma votação fechada, mesmo sem palpites.
- O ranking só depende do banco da tierlist (em revisão: "arquivado" fica no banco do Quack Bet).
- Aba sem gráfico de evolução nem "Dias na liderança". Erro visível no site e na API, não no Discord.
- Nome leva ao voto mais recente em "Votos"; cada ciclo, ao voto daquela votação; quem faltou aparece com 0 e "não votou", sem link.
- A API passa a trazer nome, ID e totais, sem o tier dado a cada time. Em `/2026`, `?tipo=tierlist` cai em Acertos.
- O comando usa `TEMPORADA_TIERLIST`; usuário apagado do Discord aparece com nome genérico.

Rodada 2:

| Decisão | Escolha | Origem |
|---|---|---|
| O que conta como "jogo com resultado" | Os 380 jogos com resultado registrado (`/registrar_resultado`) ou arquivados no Quack Bet, não o placar da ESPN | usuário |
| Jogo adiado sem nova data, apagado do Quack Bet | Conta como arquivado enquanto estiver fora do Quack Bet, com limite de 10 jogos. Se voltar, o ranking volta a ser parcial até ele ser resolvido | usuário |

Assumido na rodada 2 (mostrado ao usuário, sem correções):
- Votos, placares e tabela vêm do banco da tierlist; o do Quack Bet, do mesmo ano, é lido só para saber se a temporada acabou. Substitui o "só depende do banco da tierlist" da rodada 1.
- Bot e site usam a mesma função, só com leitura. Jogos casados pelo confronto.
- Sem o banco do Quack Bet, ou com ele vazio, o ranking funciona e a temporada não encerra.
- Jogo arquivado com placar conta na tabela; sem placar, fica fora. Se for disputado depois do encerramento, a tabela final e os destaques são recalculados.
- O erro 40 de quem faltou não vale para ciclo "sem tabela".

## Plano aprovado
**Estado: APROVADO pelo usuário em 2026-12-28, com as 8 condições do guardião de dados (seção "Impacto nos dados").**

Respostas da aprovação:
- **Plano:** "aprovar, só inserir que o valor do 'inicio x fim' pode aparecer como uma parcial durante toda a temporada, só não irá ser computado no valor oficial. Isso somente no final". Ou seja: na página e na API, o início x fim aparece como parcial em todo o estado `em_andamento`, sempre identificado como fora do total. No Discord vale a issue: ele não aparece durante o campeonato.
- **API:** pode mostrar nome e ID de quem votou (sem o tier dado a cada time).
- **Resultado registrado sem placar da ESPN:** o usuário respondeu "task 56 não irá resolver isso", lido como pergunta. A #56 (aberta) grava o placar manual também na projeção, o que resolve o caso. Mantido o que está no plano: esperar o placar e avisar quantos faltam. A #55 não depende da #56.

### Decisões acrescentadas pelo planejador
| Decisão | Escolha | Origem |
|---|---|---|
| Tudo registrado, mas falta placar na tierlist (confirmar na aprovação) | Se um jogo com status 3 não tem placar, a temporada não encerra: o ranking segue parcial, sem destaques, e avisa quantos placares faltam. Encerra sozinho quando chegarem. Arquivado sem placar não segura | assumida |
| Nome no Discord | Membro em memória ou "Usuário desconhecido", como no site, para a ordem dos empatados ser igual | assumida |
| Lista longa no Discord | Cortada antes de 4096 caracteres, com "e mais N" | assumida |

### Áreas afetadas: bot, site

### Bot (dev-bot)
| Arquivo | Mudança |
|---|---|
| `src/quack_tierlist/ranking.py` (novo) | Funções puras com as regras abaixo. Reaproveita `tiers_da_tabela` e `jogos_encerrados` de `marcas.py`. O erro máximo é calculado de `TAMANHOS_TIERS` (dá 40) |
| `src/quack_tierlist/ranking_consulta.py` (novo) | Função única usada por bot e site: lê os dois bancos do mesmo ano, chama `ranking.py` e devolve o resultado sem nomes |
| `src/quack_tierlist/tierlist_banco.py` | Nova leitura, por `_ler_votos_fechados`: votações fechadas da mais antiga para a mais nova (`fechada_em`, `id`), com os votos, e as partidas da temporada |
| `src/quack_bet/quack_banco.py` | Constante `STATUS_FINALIZADO = 3` e leitura dos status por confronto de uma temporada, com `conectar_somente_leitura`. Converte os clubes de texto para inteiro. Arquivo ou tabela ausente devolve `None`; outro erro é impresso e propagado |
| `src/utils/texto.py` (novo) | Chave de ordem alfabética sem acentos nem maiúsculas, para não criar uma terceira cópia |
| `src/utils/links_site.py` (novo) | Montagem do link com `SITE_URL`, extraída de `link_votos` com as mesmas validações |
| `commands/quack_tierlist.py` | `link_votos` e `chave_nome_clube` passam a usar os dois utilitários, sem mudar o comportamento |
| `commands/quack_bet.py` | Opção "Tierlist" no `/ranking_quack_bet`, em função separada. O fluxo de Acertos e Pontos não muda |

Regras de `ranking.py`:
1. **Ciclo:** o ciclo N compara a votação N com a tabela no fechamento da votação N+1 (`marcas.jogos_encerrados`: jogos com placar iniciados pelo menos 2h30 antes). O último usa a tabela atual, que é a final quando a temporada encerra.
2. **Situação do ciclo:** `terminado`, `parcial` ou `sem_tabela`.
3. **Acerto e erro:** acerto é tier votado igual ao real. Erro é a soma de `|tier votado − tier real|` nos 20 times.
4. **Início x fim:** a primeira votação fechada contra a tabela atual. Só entra no total, no erro e no máximo com a temporada encerrada.
5. **Máximo:** 20 por ciclo com tabela, mais 20 no encerramento.
6. **Encerramento:** entre os 380 confrontos dos 20 clubes do cadastro, nenhum está no Quack Bet com status diferente de 3 ou 4, no máximo 10 estão fora dele e todo jogo com status 3 tem placar na tierlist. Jogos casados por mandante x visitante, nunca por `partida_id`. Se um confronto tiver mais de uma linha, todas precisam estar resolvidas.
7. **Destaques:** só com a temporada encerrada, e cada um pode ter mais de uma pessoa. Maior soma: quem está na posição 1. Melhor previsão inicial: mais acertos no início x fim e, no empate, menor erro, só entre quem votou na primeira votação.
8. **Estado geral:** `sem_votacao`, `aguardando_times` (algum time sem jogo com placar; lista vazia), `em_andamento` ou `encerrada`.

Comando `/ranking_quack_bet` com Tierlist:
- Usa `TEMPORADA_TIERLIST` e calcula em `asyncio.to_thread`.
- Linha no formato atual, com `total/máximo` (`1º Fulano 21/40`). Medalhas seguem a posição dividida, e blocos vazios não são enviados.
- Avisa quando o total inclui um ciclo parcial ou quando faltam placares. O início x fim não é citado durante o campeonato.
- Com a temporada encerrada, mostra os dois destaques.
- Em `sem_votacao` e `aguardando_times`, explica que o ranking ainda não começou.
- Com `SITE_URL` válida, inclui o link `{SITE_URL}/?tipo=tierlist`.
- Em erro de leitura do banco, responde com uma mensagem e registra no log.

### Site (dev-site)
| Arquivo | Mudança |
|---|---|
| `src/site/rotas.py` | `get_tipo_ranking` recebe a temporada e aceita `tierlist` só a partir de 2027. Nova função de dados com os nomes, no cache `("ranking", temporada, "tierlist")`, chamada antes da checagem do banco do Quack Bet. `pagina_ranking` escolhe o template e `api_ranking` devolve os mesmos dados |
| `src/site/consultas_projecao.py` | `_chave_nome` passa a usar `src/utils/texto.py` |
| `src/site/templates/_seletor_ranking.html` (novo) | Seletor Acertos, Pontos e Tierlist (este só a partir de 2027) |
| `src/site/templates/ranking.html` | Usa o seletor novo. O resto não muda |
| `src/site/templates/ranking_tierlist.html` (novo) | Página do ranking, conforme o design aprovado |

A página mostra:
- Tabela com posição, pessoa, cada ciclo, início x fim, total sobre o máximo e erro.
- Ciclo parcial e ciclo "sem tabela" identificados. O início x fim traz "parcial, ainda não entra no total".
- Destaques com a temporada encerrada, aviso de placares faltando e regras curtas.
- Um aviso claro no lugar da tabela em `sem_votacao` e `aguardando_times`.

A API (`/api/ranking?tipo=tierlist`) devolve:
- Gerais: `tipo`, `estado`, `maximo`, `jogos_sem_placar` e `destaques` (`null` até o encerramento).
- `ciclos`: votação, rodada, fechamento e situação.
- `inicio_fim`: votação e se já foi somado.
- `ranking`: posição, `user_id`, membro, total, erro, acertos e erro por ciclo e do início x fim, e se a pessoa votou.

### Banco de dados
Nenhuma alteração de dados, schema ou migração. Somente leitura de `quack_bet_{ano}_br_tierlist.db` (`votacoes`, `votos`, `partidas`) e `quack_bet_{ano}_br.db` (`jogos`: `clube_casa`, `clube_visitante`, `status`).

### Comandos e tarefas agendadas
`/ranking_quack_bet`: nova opção "Tierlist" e descrição do parâmetro atualizada, sincronizada no próximo início do bot. Nada muda em `src/schedule.py`.

### Precisa de site: sim
Muda a página Ranking (`/`): seletor com três opções e a nova tela `/?tipo=tierlist`, com os estados sem votação, aguardando times, em andamento, faltando placar e encerrada, no computador e no celular.

### Como verificar
Siga `docs/como_testar.md`, numa cópia temporária e sem importar `main.py`. O banco da tierlist de 2027 não existe na worktree: crie-o **na cópia** com `setup_tierlist_database()` e preencha votos e placares fictícios. Os 380 confrontos estão em `quack_bet_2027_br.db`.

| Critério da issue | Teste |
|---|---|
| Só os ciclos somam, máximo 80 | 4 votações fechadas, temporada aberta: máximo 80, e o total é a soma dos ciclos |
| Encerrada soma o início x fim, máximo 100 | Os 380 jogos com status 3 ou 4 e todos os placares: máximo 100. O exemplo 9, 12, 14, 13 e 8 dá 56 |
| Máximo acompanha as votações | 1, 2 e 5 votações: 20, 40 e 100; encerrada: 40, 60 e 120 |
| Ciclo terminado não muda | Acrescentar jogos posteriores ao corte: o ciclo fica igual e o parcial muda |
| Início x fim usa a primeira votação fechada | IDs fora da ordem de fechamento: vale a de menor `fechada_em` |
| Início x fim parcial não altera o ranking | Mudar só os votos da primeira votação que afetam a tabela atual: total e posição iguais, na página e na API |
| Destaques só no fim, podendo ser de pessoas diferentes | Antes: `null`. Depois: vencedores diferentes e um caso de empate |
| Quem faltou fica com 0 | Aparece com 0 e "não votou". Com o mesmo total, fica atrás de quem votou com erro menor que 40 |
| Votação aberta não aparece | Nenhum voto dela na página, na API ou no comando |
| Algum time sem jogar | Página com aviso, API `aguardando_times`, comando explica |
| Mesma ordem e totais no comando e no site | Comparar o embed, com interação simulada, e a API, incluindo empatados |
| Sem votação fechada | Página e comando explicam que o ranking não começou |
| Sem `SITE_URL` | Vazia ou inválida: embed sem link. Válida: link certo, sem barra dupla |
| Acertos e Pontos iguais; sem Tierlist em 2026 e na Copa | Comparar a API e o embed antes e depois. `/2026?tipo=tierlist` mostra Acertos, e `/copa` não muda |
| Celular e nada gravado | Capturas em largura de celular e computador, e hash dos bancos igual antes e depois das consultas |

Casos extras:
- **Encerramento:** um jogo com status 2 não encerra. Com todos os outros resolvidos, 10 confrontos fora do Quack Bet encerram, e 11 não. Banco ausente ou vazio não encerra.
- **Placar faltando:** em jogo com status 3 não encerra e mostra o aviso; em arquivado, encerra.
- **Jogo que volta ao Quack Bet:** com status 0, o ranking volta a ser parcial.
- **Ciclo sem tabela:** duas votações fechadas antes dos jogos deixam o primeiro ciclo fora do máximo e do erro.
- **Regressão:** `/tierlist pessoa` e a página "Votos" continuam iguais.

### Riscos
- Um resultado esquecido no registro manual segura os destaques.
- Um jogo com status 3 cujo placar da ESPN nunca chega impede o encerramento e não pode mais ser arquivado. O aviso torna isso visível.
- Ciclo terminado ainda pode mudar com placar atrasado ou corrigido de jogo anterior ao corte.
- Destaques podem mudar ou sumir se um jogo arquivado for disputado depois ou se um apagado voltar.
- Votação fechada por engano cria um ciclo e muda o máximo.
- A API passa a mostrar quem votou na tierlist, o que hoje só aparece nas páginas.
- O site pode ficar até `SITE_CACHE_SECONDS` atrás do comando.

## Impacto nos dados
Veredito do guardião (plano): **LIBERADO COM CONDIÇÕES**. Só leitura; sem escrita, schema, migração, backup ou recálculo. Nenhuma alteração de dados autorizada nem necessária.

Na implementação:
1. As leituras novas usam só `conectar_somente_leitura` (na tierlist, por `_ler_votos_fechados`). Nunca `get_db_connection()` dos módulos do bot (na temporada ativa abre com escrita e cria o arquivo), nem funções que o usam: `contar_partidas`, `get_rodada_atual`, `get_votacao_aberta`, `get_tierlist_atual`, `contar_votantes`.
2. Ler tudo com `fetchall()` e fechar a conexão em `finally` antes de calcular, buscar nomes ou abrir o outro banco. Nunca os dois bancos abertos juntos (leitura pela metade bloqueia o `commit` do bot).
3. No banco do Quack Bet, só arquivo ou tabela ausente vira `None`, conferidos com `exists()` e `sqlite_master`, sem capturar todo `OperationalError`. "database is locked" é propagado.
4. `STATUS_FINALIZADO` é só acréscimo. Não alterar `registrar_resultado`, `arquivar_jogo` nem outro SQL de escrita.
5. Confronto repetido em `partidas`: um jogo com status 3 "tem placar" se pelo menos uma linha do confronto tiver placar. A regra "todas resolvidas" vale só para `jogos`.
6. Votos só de votações com `status = 'fechada'` e da temporada pedida.

Nos testes:

7. Rodar tudo numa cópia temporária do projeto (`setup_tierlist_database()` e os Cogs criam bancos na `data/` de onde o código roda).
8. Casos extras: confronto repetido em `partidas` com placar em uma só linha; arquivo da tierlist ausente, que continua ausente depois da página, da API e do comando; banco travado, em que o comando responde com a mensagem de erro e o site não mostra ranking vazio.

No deploy: nada próprio desta task. Enviar o código sem `data/`, `*.db` nem o `.jsonl` de palpites apagados.
## Design escolhido
**Opção B ajustada (aprovada pelo usuário em 2026-12-28).** Maquete, referência visual e de textos: `C:\Users\bruno\AppData\Roaming\orca\chat-scratch\9360faef78650a4959e32f9c18e6f0da\ranking-tierlist-opcao-b2-55.html` (local, sem link publicado).

**Topo:** `h1` "Ranking da Tierlist"; subtítulo "Brasileirão 2027 · N pessoas · máximo de X acertos até agora" (encerrada: "· temporada encerrada"); seletor Acertos, Pontos e Tierlist abaixo do subtítulo em todos os estados; aviso do estado; legenda das cores.

**Um bloco por pessoa** (`table.ordenavel` em blocos, como em `votos.html`, com `role` nas linhas e células):
- **Esquerda:** posição (👑/🥈/🥉 seguindo a posição dividida), avatar e nome. O nome leva ao voto mais recente da pessoa em "Votos".
- **Meio, em cima:** barra da temporada. Um trecho por ciclo, com largura `acertos / maximo * 100%`; parcial listrado; sem tabela ou não votou, sem trecho. `aria-hidden`.
- **Meio, embaixo:** uma linha com os ciclos à esquerda ("Rodada 11 12/20", mais "parcial", "não votou" ou "sem tabela"), cada um com link para o voto daquela votação, e o **início x fim fixo no canto direito**.
- **Direita:** total em destaque ("47 de 80").

**Cores por faixa de acerto** (ciclos, trechos da barra, total e, na temporada encerrada, início x fim):
- laranja: menos de 50% (inclui quem não votou);
- amarelo: de 50% até menos de 75% (10/20 é amarelo);
- verde: 75% ou mais (15/20 é verde).
- Total: acertos sobre o máximo até o momento. O número fica na cor do texto; a faixa vai no fundo suave e na borda.
- Ciclo sem tabela: neutro, com "–".

**Início x fim:**
- Durante o campeonato: borda tracejada e fundo azul suave, sem cor de faixa e fora da barra.
- "Fora do total" e "Erro (desempate): N" aparecem ao passar o mouse, no foco do teclado e ao tocar no celular. O erro é o total do desempate do ranking, não só o do início x fim. É um botão, não um link.
- Temporada encerrada: vira o último trecho da barra, fica no mesmo canto com a cor da faixa, sem tracejado, e o texto passa a "Somado ao total".

**Nome do ciclo:** "Rodada N"; sem rodada gravada, "Votação" e a data do fechamento.

**Celular:** posição, nome e total na primeira linha; barra e linha dos ciclos embaixo, com o início x fim ainda à direita. Alvos de toque com pelo menos 34px. Não copiar o `.pessoa::after` de `votos.html`, que bloquearia os links dos ciclos.

**Textos por estado**
| Estado | Texto |
|---|---|
| Em andamento | "O ciclo da rodada 31 é parcial: já entra no total e muda a cada jogo. O início x fim ainda não entra." |
| Faltam placares | "Faltam 2 placares para encerrar o ranking" e "Todos os jogos já têm resultado registrado. O total segue parcial e o início x fim só será somado quando os placares chegarem." |
| Encerrada | Dois `.metrica`: "Maior soma" (nome, "58 de 100 acertos") e "Melhor previsão inicial" (nome, "12 de 20 no início x fim"). Empate: "Téo e Caju", com "empatados" no detalhe |
| Aguardando times | `.card.hero.calmo`: "O ranking começa quando os 20 times tiverem jogado"; "Os votos já fechados estão guardados e entram na conta assim que houver tabela completa."; botão "Ver os votos" |
| Sem votação | `.card.hero.calmo`: "Nenhuma votação fechada em 2027"; "O ranking aparece depois que a primeira votação da tierlist fechar no Discord."; botão "Ver a projeção" |

**Regras (card "Como funciona", no fim):** os 5 itens da maquete.
## Qualidade (aplicadas / só listadas)
**Aplicadas** (sem reteste do `testador`; os devs confirmaram a saída idêntica):
- Q1 (dev-bot): `TOTAL_CLUBES` no lugar de "20" na mensagem de "aguardando times" de `commands/quack_bet.py`.
- Q2 (dev-bot): variável `nome` vira `categoria` em `ranking.ordenar_por_nome`.
- Q3 (dev-site): a barra acha o ciclo pela posição, como os chips, em `ranking_tierlist.html`.

**Só listadas:**
- Q4: definir "Usuário desconhecido" num só lugar (`commands/quack_bet.py` e `src/site/rotas.py`), já que a ordem dos empatados depende de o nome ser igual nos dois.
- Q5: compartilhar o CSS da tabela em blocos entre `votos.html` e `ranking_tierlist.html`.
## Arquivos alterados
**Bot (dev-bot)**
- `src/quack_tierlist/ranking.py` (novo): `montar_ranking`, `ordenar_por_nome`, estados e situações
- `src/quack_tierlist/ranking_consulta.py` (novo): `get_ranking_tierlist(temporada)`, única para bot e site
- `src/quack_tierlist/tierlist_banco.py`: `get_dados_ranking`; `_ler_partidas` extraída de `get_dados_votacao`
- `src/quack_bet/quack_banco.py`: `STATUS_FINALIZADO` e `get_status_por_confronto`
- `src/utils/texto.py` (novo): `chave_alfabetica`
- `src/utils/links_site.py` (novo): `link_site`
- `commands/quack_tierlist.py`: usa os dois utilitários
- `commands/quack_bet.py`: opção Tierlist no `/ranking_quack_bet`

**Site (dev-site)**
- `src/site/rotas.py`: `get_tipo_ranking` com temporada, `dados_ranking_tierlist`, `faixa_acerto` (regra única das cores)
- `src/site/consultas_projecao.py`: `_chave_nome` trocada por `chave_alfabetica`
- `src/site/templates/_seletor_ranking.html` (novo), `ranking_tierlist.html` (novo) e `ranking.html` (seletor)

**Documentação (documentador)**
- `CLAUDE.md`, `README.md` e, em `.claude/rules/`, `quack_tierlist.md`, `quack_bet.md`, `site.md`, `arquitetura.md` e `quack_bet_aposta.md`

Diferenças em relação à maquete: barra "Ordenar por" (da `table.ordenavel`, como em "Votos"); ciclo de quem não votou sem link, como no plano; balão do início x fim fora do botão, com script curto para toque e Esc; até 360px, o botão do início x fim pode quebrar em duas linhas. A API traz também `ultima_votacao_id`.

Decisões do dev-bot: `jogos_sem_placar` só é maior que zero quando o placar é a única coisa que falta para encerrar; a tabela só vale com exatamente os 20 clubes do cadastro; o link sai só no embed do ranking.
## Testes
**A bateria completa do `testador` foi interrompida a pedido do usuário e não tem resultado.** O que há são as verificações dos próprios agentes, em cópias temporárias e com dados fictícios:
- **dev-bot:** estados, ciclos, início x fim, encerramento (10 e 11 confrontos fora, arquivado, placar faltando), comando com banco travado e com `SITE_URL` vazia, inválida e válida; embed de Acertos e Pontos idêntico ao do `HEAD`.
- **dev-site:** todos os estados em 1200px, 390px e 320px; links para "Votos"; API de Acertos, Pontos, 2026, Copa e Projeção idêntica à do `HEAD`; balão com mouse, toque e teclado; banco corrompido dá 500.
- **guardiao-dados:** só conexões de leitura, uma por vez; banco travado dá erro no comando, na página e na API; tierlist ausente continua ausente.

- **revisor:** 120 temporadas aleatórias, com o comando e a API iguais entre si e a um cálculo independente (posição, nome, total e máximo; 65 com empate); corte de 2h30 no segundo exato; casos de encerramento; banco travado; 150 pessoas no embed (4073 caracteres); APIs antigas idênticas às do `HEAD`.

**Não testado:** aparência do tema escuro; celular de verdade; leitor de tela; comando no Discord real.
## Revisão
**APROVADO.** Todos os critérios de aceitação atendidos; no celular, a verificação foi só a do dev-site (390px e 320px). Ressalvas menores e opcionais:
1. O `paths:` de `.claude/rules/quack_bet.md` não lista `projecao.py` nem `marcas.py`.
2. Em `/ranking_quack_bet`, um apelido com três crases quebraria a formatação do embed (Acertos e Pontos já têm o mesmo problema). Não aplicada.
## Fora do escopo

### Sem o banco do Quack Bet, a página inicial não leva ao Ranking da Tierlist
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/templates/ranking.html`, bloco `sem_quack_bet`
- Etapa: revisor
- Destino: documentada em docs/pendencias/ranking-tierlist-sem-link-sem-quack-bet.md

**O que acontece:** o estado vazio "O Quack Bet ainda não começou" não mostra o seletor, então não há link para `/?tipo=tierlist`, embora esse ranking funcione sem aquele banco.
**Quando acontece:** só se o arquivo do Quack Bet da temporada não existir ou estiver sem tabelas. O bot o cria ao iniciar, então é raro em produção. Visto só no código.
**Impacto:** quem entra pela página inicial não descobre o ranking. O link direto e o do Discord funcionam.
**Sugestão:** incluir `_seletor_ranking.html` também nesse estado.

### O banco de 2027 do projeto principal ganhou a coluna `rodada` durante esta execução
- Tipo: risco
- Gravidade: baixa
- Onde: `C:\Users\bruno\Documents\quack\Quack-Bot\data\quack_bet\quack_bet_2027_br.db`, tabela `jogos`
- Etapa: guardiao-dados (diff)
- Destino: descartada: a issue #64 registra que o banco atualizado pela #60, já mergeada, foi copiado e conferido em 28/12/2026

**O que acontece:** o arquivo foi alterado às 17:47:55 e tem `rodada INTEGER`, preenchida nos 380 jogos. Nada mais em `jogos` mudou em relação à cópia da worktree.
**Quando acontece:** a coluna é a mesma que o commit `8b634f4` (#60), da worktree `gravar-a-rodada-dos-jogos-de-2027-e-mostra-la-no`, cria. A origem provável é um teste local da #60, não confirmada. O código da #55 não cria essa coluna.
**Impacto:** nenhum na #55. O projeto principal está na `develop`, que ainda não tem a #60, então o banco está à frente do código, e worktrees novas já o copiam assim.
**Sugestão:** o usuário confirmar se foi ele quem rodou a #60 ali. Se não foi, investigar antes do próximo deploy.

### `/proximos_jogos` anota o parâmetro com o tipo errado
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `commands/quack_bet.py`, `proximos_jogos`
- Etapa: analista-qualidade
- Destino: já documentada em docs/pendencias/proximos-jogos-com-tipo-de-interacao-errado.md

**O que acontece:** o parâmetro está anotado como `discord.Integration`, e não como `discord.Interaction`.
**Quando acontece:** na checagem de tipos, onde o `pyright` aponta 3 erros. Sem falha vista em execução.
**Impacto:** ruído na análise e confusão para quem lê.
**Sugestão:** trocar a anotação para `discord.Interaction`.

### A ordem dos empatados em "Dias na liderança" muda a cada reinício
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/consultas.py`, `get_liderancas` (laço sobre `trecho["lideres"]`, um `frozenset`)
- Etapa: dev-site
- Destino: já documentada em docs/pendencias/lideranca-com-empate-muda-de-ordem.md

**O que acontece:** jogadores com os mesmos dias e vezes saem em ordem diferente em `lideranca.todos`.
**Quando acontece:** entre execuções do processo, com o mesmo banco. Visto em `/api/2026/ranking`; com a semente de hash fixa, a diferença some.
**Impacto:** a API muda sem o dado mudar. Pelo código, a ordem da tabela e a cor de líderes empatados também podem mudar, mas isso não foi visto na tela.
**Sugestão:** desempatar por `user_id` no `jogadores.sort`.

### O designer-site não consegue publicar artefatos
- Tipo: dívida técnica
- Gravidade: média
- Onde: `.claude/agents/designer-site.md`, campo `tools`
- Etapa: designer-site
- Destino: task #54 (já aberta)

**O que acontece:** o agente lista `mcp__claude-artifacts__*`, mas elas não chegam à sessão, e ele não tem `Write` como alternativa.
**Quando acontece:** nesta execução e em pelo menos três anteriores, segundo os registros.
**Impacto:** a etapa sempre depende de outro agente para gerar as maquetes.
**Sugestão:** permitir escrita só na pasta temporária de visuais, ou corrigir o acesso às ferramentas. Já registrado em `2026-12-28-votos-por-tier-no-tooltip.md`.

### "Votos" não mostra o acerto do fim do ciclo
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/templates/votos.html`, placar da pessoa
- Etapa: designer-site
- Destino: documentada em docs/pendencias/votos-sem-acerto-do-fim-do-ciclo.md

**O que acontece:** a página compara o voto com a tabela atual e com a do próprio fechamento (ou a tierlist do servidor), não com a do fechamento seguinte.
**Quando acontece:** ao clicar num ciclo terminado do novo ranking.
**Impacto:** a pessoa clica em 9/20 e pode encontrar outros números.
**Sugestão:** mostrar também o resultado do ciclo em "Votos". Por ora, a regra 5 da página do ranking explica a diferença.

### Jogo com ID trocado pela ESPN pode contar duas vezes na tabela da tierlist
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_tierlist/tierlist_banco.py`, `salvar_partidas`; `src/quack_tierlist/projecao.py`, `calcular_projecao`
- Etapa: guardiao-dados (plano)
- Destino: já documentada em docs/pendencias/jogos-duplicados-se-espn-trocar-id.md

**O que acontece:** as partidas são gravadas por `partida_id`, e a linha antiga nunca é apagada. `calcular_projecao` soma todas as linhas com placar, sem juntar as do mesmo confronto. A duplicação já está em `.claude/rules/quack_tierlist.md`, mas não a soma em dobro.
**Quando acontece:** se a ESPN trocar o ID de um jogo que já tinha placar, ou devolver dois eventos encerrados do mesmo confronto. Visto no código, sem caso real.
**Impacto:** pontos em dobro para os times do jogo, o que pode mudar os tiers reais na Projeção, em "Votos" e no ranking novo.
**Sugestão:** contar um jogo por confronto na leitura, sem apagar nada do banco. Muda telas atuais, então pede uma task própria.

### Usuário apagado do Discord derruba o `/ranking_quack_bet`
- Tipo: bug
- Gravidade: média
- Onde: `commands/quack_bet.py`, `ranking_quack_bet`
- Etapa: planejador
- Destino: documentada em docs/pendencias/ranking-cai-com-usuario-apagado.md

**O que acontece:** o comando chama `fetch_user` para cada pessoa, uma por vez e sem tratar erro. Já consta em `.claude/rules/quack_bet.md`, mas não em `docs/pendencias/`.
**Quando acontece:** em Acertos e Pontos, se alguém do ranking não existir mais ou se o Discord falhar na busca. Não reproduzido, só lido no código.
**Impacto:** ninguém recebe o ranking, e com muitos jogadores a resposta fica lenta.
**Sugestão:** usar primeiro os membros em memória e um nome genérico em caso de falha, como no ranking da Copa.

### Ranking muito longo não cabe na mensagem do Discord
- Tipo: risco
- Gravidade: baixa
- Onde: `commands/quack_bet.py`, `ranking_quack_bet`
- Etapa: planejador
- Destino: documentada em docs/pendencias/ranking-longo-nao-cabe-na-mensagem.md

**O que acontece:** todos os jogadores vão numa única descrição, que o Discord limita a 4096 caracteres. Já consta em `.claude/rules/quack_bet.md`, mas não em `docs/pendencias/`.
**Quando acontece:** em Acertos e Pontos, com cerca de 90 a 100 jogadores (estimativa pelo tamanho da linha).
**Impacto:** o envio falha e o comando fica sem resposta.
**Sugestão:** cortar a lista com um aviso ou paginar, como no `/ranking_copa`.

### Jogo apagado por adiamento e nunca remarcado não pode ser arquivado
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_bet/quack_banco.py`, `_apagar_jogo` e `arquivar_jogo`
- Etapa: planejador
- Destino: documentada em docs/pendencias/jogo-apagado-por-adiamento-nao-arquivavel.md

**O que acontece:** a rotina apaga o jogo e os palpites, e só recadastra o jogo quando há nova data. O `/arquivar_jogo` só encontra jogos cadastrados.
**Quando acontece:** se um jogo já postado for adiado sem data e nunca for remarcado. Visto no código, sem reproduzir.
**Impacto:** o jogo some do Quack Bet sem registro de como terminou, e a temporada fica com menos de 380 jogos na página Jogos. A cópia fica só no `.jsonl`.
**Sugestão:** permitir registrar esse confronto como arquivado, ou recadastrá-lo já arquivado.
