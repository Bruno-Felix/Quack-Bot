---
paths:
    - 'commands/site.py'
    - 'src/site/**'
    - 'src/quack_bet/quack_banco.py'
    - 'src/quack_tierlist/projecao.py'
    - 'src/quack_tierlist/marcas.py'
    - 'src/quack_tierlist/tierlist_banco.py'
    - 'src/quack_tierlist/ranking.py'
    - 'src/quack_tierlist/ranking_consulta.py'
    - 'src/utils/texto.py'
    - 'src/utils/bancos.py'
    - 'src/utils/clubes_br.py'
    - 'src/utils/datas.py'
    - 'src/data/times_br.json'
    - 'src/data/times_br_2027.json'
    - 'src/utils/rodadas_br.py'
    - 'src/data/rodadas_br_2027.json'
    - 'src/quack_bet_copa/quack_copa_banco.py'
    - 'static/quack_bet/classificacao_grupos_copa.json'
    - 'squarecloud.config'
---

# Site do Quack Bet

**Arquivo:** `commands/site.py` — Cog `Site`
**Lógica/dados:** `src/site/rotas.py`, `src/site/consultas.py`, `src/site/consultas_copa.py`, `src/site/consultas_projecao.py`, `src/site/protecao.py`, `src/site/templates/*.html` · bancos `data/quack_bet/quack_bet_{ano}_br.db` (um por temporada), `quack_bet_{ano}_br_tierlist.db` (um por temporada) e `quack_bet_2026_copa.db` (somente leitura; caminhos em `src/utils/bancos.py`)
**Variáveis:** `SITE_PORT` (padrão `80`), `SITE_CACHE_SECONDS` (padrão `60`), `SITE_LIMITE_POR_MINUTO` (padrão `60`)

Site de visualização dos dados do Quack Bet (Brasileirão 2027 e 2026, e Copa do Mundo 2026), servido **dentro do processo do bot** com `aiohttp.web`. Não tem login: o link é aberto, mas não é divulgado.

**Seletor de competição:** menu `<details>` no canto direito do header, agrupado em Brasileirão (Brasileirão 27, Brasileirão 26) e Copa do Mundo (Copa do Mundo 26), com a situação de cada item (textos fixos no dicionário `COMPETICOES` de `rotas.py`: 27 "Temporada atual", 26 "Encerrado", Copa "Encerrada"). `montar_menu_competicoes(campeonato, temporada, pagina)` monta os links: entre as temporadas do Brasileirão **mantém a seção** (Ranking, Jogos ou Projeção; página de detalhe volta para a lista); de e para a Copa vai ao Ranking. O menu muda com o campeonato: Brasileirão tem Ranking · Jogos · Projeção; Copa tem Ranking · Jogos. As páginas passam `campeonato`, `temporada` e `prefixo` ao template; as da Copa passam `campeonato = "copa"` e `prefixo = "/copa"`.

**Temporadas do Brasileirão:** `TEMPORADAS_BRASILEIRAO = (2027, 2026)`; a primeira é `TEMPORADA_PADRAO` (URLs **sem prefixo**) e a segunda é `TEMPORADA_ANTERIOR`. O Brasileirão 26 usa o prefixo `/2026` nas páginas e `/api/2026` na API (mesmas rotas, registradas duas vezes). Ano fora da lista → 404 (página `erro.html` ou JSON `{"erro": "Temporada não encontrada."}`) antes de qualquer consulta, pelos decoradores `pagina_brasileirao` / `api_brasileirao`. **Links antigos sem prefixo** (ex.: `/jogo/123` de 2026) passam a procurar no 27 e dão 404 se não existirem lá; não há redirecionamento.

## Inicialização

1. `main.py` carrega `commands/site.py` como qualquer outro Cog.
2. `Site.cog_load` chama primeiro `rotas.avisar_temporadas_divergentes()`, que só imprime `[temporadas] AVISO` se `TEMPORADA_QUACK_BET`, `TEMPORADA_TIERLIST` e `TEMPORADA_PADRAO` forem diferentes, ou se faltar em `COMPETICOES` uma delas ou um ano de `TEMPORADAS_BRASILEIRAO`. Depois monta o app (`rotas.criar_app(bot)`) e sobe um `web.TCPSite` em `0.0.0.0:SITE_PORT`. O limite de tamanho de cabeçalho é 32 KB (`max_field_size`/`max_line_size`), acima do padrão de 8190 bytes, porque navegadores com muitos cookies em `localhost` eram recusados com "Got more than 8190 bytes when reading".
3. Se a porta estiver ocupada ou sem permissão (`OSError`), o erro é impresso e **o bot continua sem o site**.
4. `cog_unload` encerra o servidor.

Na Square Cloud, o app precisa de `SUBDOMAIN` no `squarecloud.config` e de escutar na porta 80. Para rodar localmente no Windows, use `SITE_PORT=8080` no `.env` e acesse `http://localhost:8080`.

## Acesso aos dados

- O caminho do banco vem de `bancos.caminho_brasileirao(temporada)` (`data/quack_bet/quack_bet_{ano}_br.db`). `consultas.get_db_connection(temporada)` abre `bancos.conectar_somente_leitura(caminho)` (URI `file:...?mode=ro`, absoluta; SQLite **somente leitura**, nunca cria arquivo) com `row_factory = sqlite3.Row`. O site não consegue escrever no banco. As funções públicas de `consultas.py` recebem a `temporada` como primeiro argumento. `consultas.existe_banco(temporada)` exige o arquivo com as tabelas `usuarios`, `jogos` e `palpites`.
- **Brasileirão 27 sem banco do Quack Bet:** Ranking e Jogos mostram um estado vazio (`sem_quack_bet`, com link para a temporada anterior), **fora do cache**; jogo e jogador dão 404. A Projeção não depende desse banco, nem o [Ranking da Tierlist](#ranking-da-tierlist) (sem ele, só não encerra).
- Nenhum schema novo: tudo é derivado de `usuarios`, `jogos` e `palpites`.
- A projeção (`/projecao`) lê o banco da tierlist **da temporada** (`bancos.caminho_tierlist(temporada)`, `data/quack_bet/quack_bet_{ano}_br_tierlist.db`) em modo somente leitura em `consultas_projecao.get_projecao(temporada)`, filtrando `partidas` pela temporada. O 2026 é o banco congelado e o 2027 o ativo do bot. Banco ausente ou sem jogos da temporada → página com aviso e API 404. Brasileirão 27 sem jogos ou sem tierlist fechada mostra a pré-temporada (ver Páginas). O cálculo fica em `src/quack_tierlist/projecao.py` (ver [quack_tierlist.md](quack_tierlist.md)).
- A página "Votos" lê o mesmo banco da tierlist, por `tierlist_banco.get_votacoes_fechadas` e `get_dados_votacao` (somente leitura, só votações fechadas), e calcula as marcas com `marcas.calcular_marcas` (regras em [quack_tierlist.md](quack_tierlist.md#marcas-de-acerto-voto-de-cada-pessoa)). Banco ausente vira "nenhuma votação fechada"; outro erro do SQLite é impresso e vira 500.
- O modal dos times da tierlist (ver [abaixo](#modal-do-time-e-resumo-da-tierlist)) usa o mesmo banco: `get_projecao` conta os votos por time e tier **só da votação exibida** (a última fechada), e os nomes de quem votou vêm de `rotas.dados_votos` com o `votacao_id` dessa tierlist (mesmo cache da página "Votos").
- **Exceção: jogos com palpites abertos** (status 0 ou 1 com `message_id`). Os palpites ainda não estão em `palpites` (só entram no fechamento), então `rotas.preencher_palpites_abertos` (**só quando `temporada == bancos.TEMPORADA_QUACK_BET`**, a temporada que o bot está usando) os lê das reações da mensagem no Discord com `quack_banco.ler_palpites_mensagem(bot, message_id)`: canal `QUACK_BOT_CHANNEL_ID`, emojis `1️⃣/🇪/2️⃣`, bots ignorados, **sem gravar nada**. O `message_id` é buscado por `consultas.get_jogo` só para isso e removido antes de exibir. Se a leitura falhar, a página mostra um aviso (`erro_leitura`) e o erro é impresso no log.
- Clubes vêm de `get_clube(id, temporada)` (`src/utils/clubes_br.py`: 2026 pelo JSON do Cartola, 2027 pelo da ESPN), via `consultas.montar_clube(id, temporada)`, com a temporada obrigatória. Nos jogos, vale o ano de `partida_data` (`montar_jogo`); no filtro de clubes e nos "times favoritos", a temporada da página. O escudo é a imagem do emoji customizado do Discord (`https://cdn.discordapp.com/emojis/{id}.png`). Clube ausente no JSON aparece como `Clube {id}`, sem escudo, e não quebra a página. Clube sem emoji mostra um escudo vazado (SVG tracejado, macro `escudo`).
- **Rodada** (dados em [quack_bet_aposta.md](quack_bet_aposta.md#rodada-do-jogo)):
  - Jogos do Quack Bet: `consultas.montar_jogo` devolve `rodada` da coluna `jogos.rodada`, ou `None` se estiver vazia ou o banco não tiver a coluna (2026, ou 2027 antes de o bot criá-la). Não busca no JSON o que falta no banco.
  - Projeção: `consultas_projecao.get_projecao` preenche a rodada nula de cada jogo pelo JSON (`rodadas_br.rodada_do_jogo`, conforme o mando), inclusive nos "a definir", sem gravar. Só 2027 tem arquivo.
  - Copa: a `rodada` de `consultas_copa` serve aos pontos e a tela não a mostra.
- **Horário confirmado:** `consultas.get_jogo` acrescenta `horario_confirmado` ao jogo, com `quack_banco.horario_confirmado` e a temporada da página (regra em [quack_bet.md](quack_bet.md#horário-confirmado)). O campo fica fora de `montar_jogo`, então só a página e a API de um jogo o recebem; a lista de jogos, o histórico do jogador e a Copa não. Em 2026 é sempre verdadeiro. O resultado fica no cache da página, então uma confirmação nova pode demorar até `SITE_CACHE_SECONDS` para aparecer.
- As datas são formatadas pelo filtro `data`, que é `datas.formatar_data` (`src/utils/datas.py`), a mesma função do `/proximos_jogos`. Só `jogo.html` passa a confirmação (com `default(true)`, porque o jogo da Copa não tem o campo); as outras telas mostram dia e horário.
- Nome e avatar dos jogadores vêm de `bot.guilds[0].get_member(id)` (cache, intent `members`). Quem saiu do servidor, ou se o bot ainda não estiver pronto, aparece como "Usuário desconhecido".

### Pontos por jogo (recalculados)

`consultas.pontos_por_acertador(jogo)` chama `quack_banco.calcular_pontos_por_acerto` com a temporada do jogo (a mesma regra de `pontuar_usuarios`: faixas por temporada pela fração de acertadores, 200/150/100/50 em 2026 e 250/200/150/100 a partir de 2027; ver [quack_bet_aposta.md](quack_bet_aposta.md#pontuação)) para jogos com status 3, e dá `0` se ninguém acertou. É usada nos pontos pagos por jogo, no histórico do jogador, no gráfico de evolução e no card de liderança. Os pontos do Brasileirão aparecem sem casas decimais.

## Proteções

O site roda no mesmo processo do bot, então acessos em excesso não podem travar o bot nem bloquear as escritas dele no banco.

| Proteção | Onde | Como funciona |
|---|---|---|
| Banco só para leitura | `consultas.get_db_connection` | `mode=ro`: o SQLite recusa qualquer escrita. Só existem rotas `GET` |
| Consultas fora do loop | `rotas.dados_*` | Cada consulta roda em `asyncio.to_thread` (uma conexão por chamada), e o bot continua respondendo durante consultas lentas |
| Cache | `protecao.Cache` | Resultado de cada página guardado por `SITE_CACHE_SECONDS`. Um lock por chave faz com que acessos simultâneos à mesma página gerem **uma** consulta. Jogo/jogador inexistente não é guardado. Até 1000 entradas (acima disso, expiradas são descartadas e, se preciso, o cache é limpo) |
| Filtros validados | `rotas.dados_jogos`, `rotas.dados_jogador` | Status fora de 0–4 (Copa: 0–3) e clube que não existe nos jogos viram "todos"; `user_id` não numérico → 404 sem consulta. Assim, valores aleatórios não geram consultas nem entradas novas no cache |
| Limite por IP | `protecao.criar_limitador` (middleware) | Janela fixa de 60 s com até `SITE_LIMITE_POR_MINUTO` acessos por IP. Acima disso → `429` com `Retry-After`: `erro.html` nas páginas e JSON em `/api/...` (ver [Páginas de erro](#páginas-de-erro)), sem consultar banco nem Discord. O limitador é o primeiro middleware, então URLs sem rota também contam no limite. A resposta é montada por `rotas.limite_excedido`, passada a `criar_limitador`. O IP é o **último** valor de `X-Forwarded-For` (adicionado pelo proxy), ou `request.remote` sem o cabeçalho |
| Escape de HTML | `rotas.criar_app` | `autoescape` nos templates; nomes do Discord com HTML viram texto |
| Sem arquivos do disco | — | O site não serve arquivos estáticos, então os bancos, `.env` e o código não são acessíveis pela URL |

Com cache, um resultado registrado ou um palpite fechado pode demorar até `SITE_CACHE_SECONDS` para aparecer.

## Páginas

**Ícone da aba:** `templates/base.html` declara o favicon no `<head>` como SVG embutido (`data:image/svg+xml`) com o emoji 🦆 centralizado (sem a centralização, a cauda saía cortada), sem arquivo estático nem rota. Vale para todas as páginas que estendem `base.html`, inclusive `erro.html`. O desenho depende da fonte de emoji do sistema. Respostas em texto puro (405 e 500) não usam `base.html` e ficam sem o ícone.

| Rota | Conteúdo |
|---|---|
| `/?tipo=acertos\|pontos` | Ranking + gráfico de evolução do top 10 (Chart.js 4.4.1 via cdnjs). Seletor do ranking (`_seletor_ranking.html`: Acertos, Pontos e, a partir de 2027, Tierlist) à direita do título do gráfico (sem gráfico, fica acima da tabela); `tipo` ausente ou inválido → `acertos`, assim como `tierlist` em `/2026`. Subtítulo com nº de jogadores e de jogos finalizados (status 3). Todas as colunas da tabela são ordenáveis com clique no cabeçalho (JavaScript no navegador, sem nova requisição): números começam do maior, Jogador por nome (A–Z), `#` pela posição; clicar de novo inverte; empate mantém a ordem oficial. A posição (👑/🥈/🥉) é sempre a do ranking oficial |
| `/?tipo=tierlist` | [Ranking da Tierlist](#ranking-da-tierlist) (só a partir de 2027) |
| `/jogador/{user_id}` | Pontos, acertos, taxa de acerto, melhor sequência, maior zebra, perfil 1/E/2, 3 times em que mais aposta na vitória, aviso de palpite duplo e histórico completo. O histórico ganha a coluna "Rod." se algum jogo dele tiver rodada ("-" nos que não têm), e o card "Maior zebra" mostra "Rodada N" se houver |
| `/jogos?status=&clube=` | Lista de todos os jogos (mais recentes primeiro), com filtros por status (0–4, com 4 = Arquivado) e clube. Filtro inválido é ignorado. Subtítulo com os totais da temporada ("N jogos na temporada · X com resultado · Y sem resultado") e 3 cards: **Com resultado** (status 3, e % dos jogos), **Em andamento** (status 0–2) e **Arquivados** (status 4; com arquivados vira link para `?status=4`, sem eles mostra "nenhum jogo arquivado"). Os totais vêm de `consultas.get_resumo_resultados` e **não mudam com os filtros**. Os filtros ficam numa barra dentro do card da tabela, com "Mostrando N jogos" (N muda com o filtro). O selo de status da tabela, de `/jogo/{id}` e do histórico do jogador usa `STATUS_NOMES`, que inclui "Arquivado". A coluna "Rod." aparece se algum jogo da lista (já filtrada) tiver rodada ("-" nos que não têm) |
| `/jogo/{partida_id}` | No subtítulo, data e horário, ou `dd/mm/aaaa · horário a definir` quando o horário não está confirmado, seguidos de `· Rodada N` (se houver) e do ID. Resultado, total de palpites, pontos por acertador, barra 1/E/2 e os palpites em três colunas (1 · Casa, E · Empate, 2 · Visitante). Cada coluna tem cabeçalho com quantidade, % dos palpites e barra de proporção, e uma grade de avatares com o nome embaixo (ordem alfabética). Em jogo finalizado, a coluna do resultado tem borda verde, fundo verde suave (`--acerto-coluna`), anel verde nos avatares e selo "Acertou · +pontos cada"; as outras ficam com avatares em cinza. Coluna vazia mostra "Ninguém"; no celular as colunas ficam empilhadas. Em jogo com palpites abertos, os palpites vêm das reações no Discord (sem acerto/erro nem pontos) e a API traz `palpites_abertos: true` |
| `/projecao` | Tierlist do servidor (5 faixas coloridas com escudo e nome de cada clube; clicar num time abre o [modal](#modal-do-time-e-resumo-da-tierlist)) e tabela dos 20 clubes, ordenável como a do ranking (começa por Pts): posição real, tier, jogos, pontos, aproveitamento, projetado até agora, diferença, projeção final, posição projetada, simulação final e posição simulada. As posições projetada e simulada têm seta de quantas posições o time ganharia (↑) ou perderia (↓). Sem tierlist fechada, as colunas de projeção mostram `-`. A partir de 2027, a tabela marca os times no tier (ver [abaixo](#times-no-tier-na-projeção)). Card "Como funciona" com as regras. **Brasileirão 27 sem jogos:** estado vazio. **Pré-temporada** (jogos cadastrados, sem jogo disputado): início do campeonato (`primeira_partida`, hoje 27/01), botão "Copiar comando" `/tierlist_votar`, números (jogos, tierlists fechadas), passos e tabela simples #/Time/J/Pts |
| `/projecao/votos`, `/projecao/votos/{votação}`, `/projecao/votos/{votação}/{user_id}` | Página "Votos" (só a partir de 2027; ver [abaixo](#página-votos)): seletor de votação, ranking das pessoas e a tierlist da pessoa escolhida |
| `/projecao/{clube_id}` | Seletor de equipe, cards (realizado com V/E/D e aproveitamento, projetado até agora com diferença, projeção final, simulação final, jogos disputados), link "ver tabela", [resumo "Tierlist do servidor"](#modal-do-time-e-resumo-da-tierlist) (com tierlist fechada), gráfico, seção "Leituras" (um card por frase automática, no mesmo estilo dos cards do topo; ver [quack_tierlist.md](quack_tierlist.md#site)) e lista de jogos (data ou "a definir", rodada, adversário com C/F, tiers, placar, previsto e realizado como selos Vitória/Empate/Derrota; previsto com a cor do resultado (vitória verde, empate cinza, derrota vermelho); realizado em amarelo (`selo destaque`) quando bate com o previsto e cinza quando não bate; jogos futuros em cinza e com realizado `-`) |

Na tabela acima, as rotas do Brasileirão valem sem prefixo (2027) e com `/2026` (menos a página "Votos", que em `/2026` dá 404). Jogo, jogador ou time inexistente → página `erro.html` com status 404 (o link "Voltar" leva ao ranking do campeonato/temporada da página).

### Ranking da Tierlist

Template `ranking_tierlist.html`, em `/?tipo=tierlist`. As regras de cálculo estão em [quack_tierlist.md](quack_tierlist.md#ranking-da-tierlist). `rotas.dados_ranking_tierlist` chama `get_ranking_tierlist` em `asyncio.to_thread`, acrescenta nome e avatar (`com_membros`) e ordena os empatados com `ordenar_por_nome`. O cache é `("ranking", temporada, "tierlist")` e guarda também os estados sem ranking. Erro de leitura do banco não vai para o cache e vira 500. Não há gráfico nem "Dias na liderança".

**Topo:** título "Ranking da Tierlist", subtítulo com temporada, número de pessoas e máximo (com "até agora" ou "temporada encerrada") e o seletor.

| Estado | O que aparece antes do card "Como funciona" |
|---|---|
| `sem_votacao` | "Nenhuma votação fechada em {ano}" e botão "Ver a projeção" |
| `aguardando_times` | "O ranking começa quando os 20 times tiverem jogado" e botão "Ver os votos" |
| `em_andamento` | Aviso de que o ciclo atual é parcial e de que o início x fim ainda não entra; legenda e tabela |
| `em_andamento` com `jogos_sem_placar` | No lugar do aviso de parcial, "Faltam N placares para encerrar o ranking" |
| `encerrada` | Destaques "Maior soma" e "Melhor previsão inicial" (com ", empatados" quando há mais de um); legenda e tabela |

**Tabela:** um bloco por pessoa, ordenável por `#`, Pessoa, Início x fim e Total (começa pelo Total).
- Posição (👑/🥈/🥉, seguindo a posição dividida), avatar e nome. O nome leva ao voto mais recente da pessoa em "Votos".
- Barra da temporada: um trecho por ciclo com acertos, proporcional ao máximo; o parcial é listrado. Na temporada encerrada, o início x fim é o último trecho.
- Ciclos como "Rodada N" (sem rodada gravada, "Votação dd/mm"), com acertos sobre 20 e "parcial", "não votou" ou "sem tabela". Quem votou tem link para o voto daquela votação em "Votos".
- Início x fim: botão à direita, tracejado e fora da barra enquanto a temporada não encerra. Mouse, foco ou toque mostram "Fora do total" (ou "Somado ao total") e "Erro (desempate): N", que é o erro **total** usado no desempate. Fecha com Esc ou toque fora.
- Total: "N de máximo".

**Cores** (`rotas.faixa_acerto`): menos de 50% de acerto, laranja; de 50% até menos de 75%, amarelo; 75% ou mais, verde. Nos ciclos e no início x fim a base é 20; no total, o máximo até agora. Ciclo sem tabela fica neutro.

### Modal do time e resumo da tierlist

Template `_votos_time.html` (conteúdo do modal, `<dialog>`, resumo, estilo e script), usado por `projecao.html` e `projecao_clube.html`, em 2027 e em `/2026`. Só mostra a última votação fechada.

**Abrir e fechar**
- Na Projeção, cada time do card "Tierlist do servidor" continua sendo um link para a página dele. O script intercepta o clique sem tecla modificadora (e o Enter) e abre o modal; Ctrl, Cmd, Shift, Alt, botão do meio, JavaScript desligado ou navegador sem `<dialog>` seguem o link.
- Na página do time, o botão "Ver detalhes" abre o mesmo modal. Ele nasce oculto e só aparece com JavaScript.
- Fecha pelo X, Esc ou clique fora (só se o clique começou fora). O foco volta a quem abriu.
- Cada time tem um `<template>` na página, copiado para o `<dialog>` único ao abrir.

**Conteúdo do modal, na ordem**
1. Escudo, nome e média (`tierlists.media`, gravada no fechamento; "sem votos" se não houver).
2. Posição na tierlist ("10º de 20 na tierlist") e "Votação da rodada N · X votantes" (sem rodada gravada, "Votação · X votantes").
3. Placar com a quantidade de votos do time nos tiers 1 a 5.
4. Frase de empate, quando houver (ver abaixo); time sem votos mostra "Sem votos: fica no fim da ordem."
5. A regra da ordem: média, vagas 3-5-5-5-2 (de `TAMANHOS_TIERS`) e, no empate, mais votos nos tiers melhores.
6. "Quem votou em cada tier" (**só a partir de 2027** e com pelo menos um voto): avatar e nome em ordem alfabética, sem diferenciar acentos nem maiúsculas, com link para o voto da pessoa em `/projecao/votos/{votação}/{user_id}`. Quem saiu do servidor é "Usuário desconhecido". Tier sem votos não aparece na lista (o 0 fica no placar). As marcas de acerto não aparecem aqui.
7. Botão "Ver página do time", só no modal aberto pela Projeção.

**Frase de empate** (`consultas_projecao.achar_empate`): só quando há um time **de outro tier** com a mesma média (comparada em inteiros, sem arredondar); times sem voto ficam de fora. Com vários, cita o mais próximo na ordem (na mesma distância, o de melhor posição). Diz se o time fica à frente ou atrás e em qual tier os votos decidiram, ou que a ordem alfabética decidiu (votos iguais nos 5 tiers). Se os dados gravados não confirmam o motivo, a frase não aparece.

**Resumo na página do time** (card "Tierlist do servidor", depois das métricas): média, posição, votação e situação. A situação compara o tier da tierlist com o tier da posição atual na tabela (`marcas.tiers_da_tabela`, a mesma regra do verde em [quack_tierlist.md](quack_tierlist.md#marcas-de-acerto-voto-de-cada-pessoa)):

| Situação | Quando |
|---|---|
| No lugar certo | mesmo tier na tierlist e na tabela |
| Acima do previsto | tier na tabela melhor (número menor) que o da tierlist |
| Abaixo do previsto | tier na tabela pior que o da tierlist |
| Aviso "A comparação aparece quando os 20 times tiverem jogado." | algum dos 20 times ainda sem jogo com placar |

Sem tierlist fechada, o resumo não aparece.

**Quem votou e falhas:** as pessoas vão só ao template (`rotas.contexto_modal_time`), nunca à API. Se a leitura falhar com `sqlite3.Error`, ou `dados_votos` devolver `None`, a página responde 200, o modal mostra "Não foi possível carregar quem votou." no lugar da lista e o erro vai para o log.

### Times no tier na Projeção

Só a partir de 2027. `consultas_projecao.marcar_no_tier` marca os times cuja posição real está na faixa do tier dado pela última tierlist fechada (regra em [quack_tierlist.md](quack_tierlist.md#times-no-tier-projeção)).

- **Na tabela:** o nome do time vira uma peça verde com o visto e o texto oculto "no tier" (leitor de tela). Acima da tabela, a placa "N de 20 times no tier" (aparece também com 0) e a legenda "Posição atual na faixa do tier dado pelo servidor".
- **Sem marcas** (sem tierlist fechada ou com algum time sem jogo com placar): placa, legenda, peças e estilos não são gerados, e não há aviso.
- **API:** `/api/projecao` traz `acertos_servidor` e, em cada time de `tabela`, `no_tier`; `/api/projecao/{clube_id}` traz `no_tier`. Sem marcas, os dois vêm `null`. Em `/api/2026/...` os campos não existem.
- **Estilos:** o visto é o macro `sinal` de `_macros.html`, e o verde vem de `_acerto_estilo.html`, os mesmos da página "Votos".

### Página "Votos"

Template `votos.html`; as faixas de tier usam `_tierlist_estilo.html`, o mesmo da Projeção, e o sinal verde usa `_acerto_estilo.html` (as cores amarela e azul ficam em `votos.html`). Não há rota em `/api`, e o menu do topo não muda (a página conta como Projeção). A entrada é um cartão "Ver os votos" na Projeção das temporadas a partir de 2027, nos três estados (sem jogos, pré-temporada e normal). As três rotas são registradas antes de `/projecao/{clube_id}`.

- **Sem votação na URL:** abre a última fechada. Sem nenhuma fechada: 200 com aviso.
- **404:** `/2026/projecao/votos...` ("Página não encontrada."), votação aberta ou inexistente ("Votação não encontrada ou ainda aberta.") e pessoa que não votou nela ("Essa pessoa não votou nesta votação."). O ID da votação só vai ao banco se estiver na lista de fechadas.
- **Seletor:** as votações fechadas. Na tela de uma pessoa, trocar de votação a mantém se ela votou na outra; senão abre o ranking.
- **Pessoa:** posição entre os votantes, placar em placas (verde, se houver, e marca fixa) e os times em peças por tier, em ordem alfabética, com a marca escrita.
- **Ranking:** posição, nome (leva à tierlist da pessoa na votação, não a `/jogador/{id}`), "Agora" e a coluna da marca fixa, ordenável. Sem verde, a coluna "Agora" não é gerada, um aviso diz quando ela aparece e a ordem é pela marca fixa. Empatados dividem a posição, em ordem alfabética.
- **Cache:** a lista de votações fechadas fica fora do cache (o link de uma votação recém-fechada vale na hora); o resultado de cada votação é guardado por temporada e votação.

### Páginas de erro

`rotas.pagina_erro` é o único ponto que renderiza `erro.html`. O título da aba depende do erro ("Não encontrado · Quack Bet" ou "Muitos acessos · Quack Bet").

| Caso | Onde | Página | `/api/...` |
|---|---|---|---|
| Jogo, jogador, time ou temporada inexistente numa rota registrada | handlers (`nao_encontrado`) e decoradores de temporada | 404 com a mensagem do caso | 404 `{"erro": ...}` com a mensagem do caso |
| URL sem rota (ex.: `/jogoss`, `/copa/projecao`, `/2026/`) | middleware `tratar_rota_inexistente` (só `web.HTTPNotFound`) | 404 "Página não encontrada." | 404 `{"erro": "Endereço não encontrado."}` |
| Limite por IP excedido | `limite_excedido` | 429 "Muitos acessos. Tente de novo em instantes." | 429 `{"erro": ...}` com o mesmo texto |

Nos dois últimos casos não há temporada validada: `resposta_erro` devolve JSON quando o primeiro trecho do caminho é `api`, e `contexto_da_url` escolhe o menu e o "Voltar" por esse trecho (`copa` → Copa; um ano de `TEMPORADAS_BRASILEIRAO` → aquela temporada; qualquer outro → temporada padrão).

### Páginas da Copa

| Rota | Conteúdo |
|---|---|
| `/copa?aba=palpites\|grupos` | Duas abas (padrão `palpites`; valor inválido → `palpites`). **Palpites por jogo:** gráfico de evolução dos pontos do top 10 e tabela ordenável (#, jogador, pontos, acertos, palpites, taxa de acerto, participação), ordenada por pontos e depois acertos. **Apostas pré Copa** (aposta da fase de grupos): ranking das apostas finalizadas (total, líderes x/4, classificados x/8, lanternas x/4) e tabela com as escolhas de cada jogador, com os acertos em verde. Quem acertou as 16 escolhas (`cravou`) tem a linha com fundo dourado e selo "🎯 Cravou". Essa tabela não tem a coluna `#`: a posição oficial fica em `data-posicao` na linha. Categoria com todas as escolhas certas (`completa`) tem o número em verde. Os dois campos também vêm na API. Sem `classificacao_grupos_copa.json` → aviso |
| `/copa/jogos?fase=&selecao=&status=` | Jogos (mais recentes primeiro) com data, fase, confronto com bandeira, resultado, contagem 1/E/2 e pontos pagos. Filtros por fase (Grupo A–L, 16 avos, oitavas, quartas, semi, final), seleção e status; valor inválido é ignorado |
| `/copa/jogo/{partida_id}` | Mesmo template do Brasileirão (`jogo.html`), com a fase no subtítulo e pontos inteiros. Palpites abertos são lidos das reações no Discord, como no Brasileirão |
| `/copa/jogador/{user_id}` | Mesmo template do Brasileirão (`jogador.html`), sem o card "Maior zebra" (pontos fixos por fase) e com as seleções em que mais aposta |

#### Dados da Copa (`consultas_copa.py`)

- Lê `data/quack_bet/quack_bet_2026_copa.db` (`bancos.CAMINHO_COPA`) em modo somente leitura (`bancos.conectar_somente_leitura`). Seleções mostram a bandeira como imagem do flagcdn (`https://flagcdn.com/{código}.svg`), porque o Windows não desenha emojis de bandeira (mostra as letras). O código vem do próprio emoji em `selecoes.bandeira` (`consultas_copa.codigo_bandeira`): letras regionais viram o código ISO (`🇧🇷` → `br`) e as bandeiras com tags viram subdivisão (Inglaterra → `gb-eng`, Escócia → `gb-sct`). A URL vai em `escudo`, como o escudo dos clubes; se a imagem não carregar, o macro `escudo` troca pelo emoji. Emoji não reconhecido → só o emoji. No `<select>` de seleção de `/copa/jogos` continua o emoji (select não aceita imagem).
- A data do banco (`dd/mm/YYYY` + `HH:MM`) é convertida para `YYYY-MM-DD HH:MM:SS`, para ordenar e reaproveitar os filtros `data`/`dia`.
- **Jogos ocultos:** status 0 sem `message_id` (nunca postados). Remove as cópias das oitavas que há no banco (IDs 105–110); elas também dão 404 na página do jogo.
- **Pontos por acerto** (`PONTOS_POR_RODADA`): 1 nas rodadas 1–3 (grupos), 2 nas rodadas 4–5 (16 avos e oitavas), 3 nas rodadas 6–8 (quartas, semi, final e 3º lugar). Não estão no banco; é a tabela que bate com `usuarios.pontos` de todos os jogadores. Usada nos pontos pagos, no histórico do jogador e no gráfico.
- O total do ranking é `usuarios.pontos` (oficial). Acertos, palpites e participação são calculados a partir de `palpites` (a Copa não tem a coluna `acertos`).
- A fase `final` tem dois jogos: o mais cedo é rotulado "Disputa de 3º lugar".
- **Aposta dos grupos** (`get_ranking_aposta_grupos`): só as apostas com `finalizada = 1`. Os acertos são as escolhas de cada categoria que aparecem na lista correspondente do JSON de classificação (`lideres` em `primeiros_colocados`, `classificados` em `classificados`, `lanternas` em `ultimos_colocados`). Ordena pelo total de acertos e depois por `user_id`; as não finalizadas só entram na contagem `nao_finalizadas`. O banco é lido em modo somente leitura, e o JSON, pelo caminho absoluto a partir da raiz do projeto.

O gráfico da projeção (Chart.js) tem no eixo os jogos disputados por data e depois os que faltam, rotulados `Adversário (C|F)`. Linhas: realizado (verde, pontos coloridos pela diferença: verde positiva, vermelho negativa, amarelo zero), projetado (rosa), projeção final (azul tracejada) e simulação final (cinza tracejada), as duas tracejadas partindo do último realizado. Um plugin próprio escreve a diferença acumulada (realizado − projetado) em cada ponto. A tooltip mostra o resultado previsto pela regra e o realizado naquele jogo (Vitória/Empate/Derrota, pontos e placar; vem de `grafico.detalhes`), os valores acumulados de cada linha e a diferença.

O script de ordenação das tabelas fica em `templates/_ordenavel.html`, incluído no ranking, no Ranking da Tierlist, no ranking da Copa, na projeção e na página "Votos". Ele age sobre a única `table.ordenavel` da página e, no desempate, usa a posição oficial de `data-posicao` na linha ou, sem esse atributo, da coluna 0.

### API (JSON)

`/api/ranking?tipo=` (padrão `acertos`; inclui `total_jogos` e `lideranca`), `/api/jogador/{user_id}`, `/api/jogos?status=&clube=` (devolve `jogos` e `resumo` com `total`, `com_resultado`, `em_andamento` e `arquivados`), `/api/jogo/{partida_id}` (inclui `horario_confirmado`; `partida_data` segue com o horário do banco, mesmo provisório). Os jogos de `/api/jogador`, `/api/jogos` e `/api/jogo` trazem `rodada` (`null` sem rodada), e os de `/api/projecao/{clube_id}`, em 2027, vêm com ela preenchida. As demais: `/api/copa/ranking` (as duas abas: `ranking`, `grafico` e `aposta_grupos`), `/api/copa/jogos?fase=&selecao=&status=`, `/api/copa/jogo/{partida_id}`, `/api/copa/jogador/{user_id}`, `/api/projecao` (tierlist e tabela, sem os jogos; inclui `primeira_partida` e `tierlists_fechadas`; a `tierlist` tem `votacao_id` e, em cada time, `media`, `tier`, `posicao`, `votos` (quantidade nos tiers 1 a 5), `total_votos`, `empate` (`rival`, `a_frente`, `tier`, ou `null`), `tier_tabela` e `situacao` (`certo`, `acima`, `abaixo` ou `null`)), `/api/projecao/{clube_id}` (clube com jogos, séries do gráfico, `leituras`, com o texto em HTML, e `resumo_tierlist`, com `media`, `posicao`, `tier`, `tier_tabela`, `situacao`, `rodada_referencia` e `votantes`, ou `null`). A partir de 2027, as duas trazem também as marcas de [times no tier](#times-no-tier-na-projeção) (`acertos_servidor` e `no_tier`). São os mesmos dados das páginas, **menos quem votou** nos times da Projeção e a página "Votos"; as do Brasileirão também existem em `/api/2026/...`.

`/api/ranking?tipo=tierlist` (só 2027 em diante; em `/api/2026` cai em `acertos`) **traz nomes e IDs de quem votou**, sem o tier dado a cada time: `tipo`, `estado`, `maximo`, `jogos_sem_placar`, `destaques` (`null` até o encerramento; `maior_soma` e `melhor_previsao`, com `user_ids`, `acertos` e `maximo`), `ciclos` (`votacao_id`, `rodada_referencia`, `fechada_em`, `situacao`), `inicio_fim` (`votacao_id`, `somado`; `null` sem votação) e `ranking` (`posicao`, `user_id`, `membro` com `nome` e `avatar`, `total`, `erro`, `ciclos` com `votacao_id`, `votou`, `acertos` e `erro`, `inicio_fim` com `votou`, `acertos` e `erro`, e `ultima_votacao_id`). Inexistente (inclusive URL sem rota em `/api/...`) → `{"erro": ...}` com 404; limite por IP excedido → `{"erro": ...}` com 429 (ver [Páginas de erro](#páginas-de-erro)).

### Métricas do ranking

| Métrica | Cálculo |
|---|---|
| Pontos / Acertos | `usuarios.pontos` / `usuarios.acertos` (totais oficiais) |
| Palpites | linhas de `palpites` do usuário em jogos com status 3 |
| Taxa de acerto | acertos ÷ palpites |
| Acertos por rodada | acertos ÷ (jogos finalizados ÷ `JOGOS_POR_RODADA` = 10). O divisor é o mesmo para todos, então ordena igual a Acertos |
| Participação | jogos distintos com palpite do usuário **em jogos com status 2 ou 3** ÷ jogos com status 2 ou 3 (os dois lados ignoram arquivados e jogos ainda abertos; antes o numerador contava qualquer jogo com palpite) |

O gráfico de evolução acumula, por dia (`substr(partida_data, 1, 10)`), os pontos recalculados de cada jogo acertado (`tipo=pontos`) ou a quantidade de palpites certos (`tipo=acertos`). O top 10 do gráfico segue o critério escolhido.

### Dias na liderança

Card abaixo do gráfico no ranking, seguindo o seletor Acertos/Pontos. `consultas.get_liderancas(tipo, hoje)` usa a mesma base do gráfico (placar acumulado por dia de jogo, recalculado a partir de `palpites`); `hoje` é a data de Brasília, passada por `rotas.dados_ranking`.

- **Trecho:** cada dia de jogo em que o conjunto de líderes muda abre um trecho, que vai até a véspera do próximo trecho; o último vai até hoje (inclusive). Dias antes de alguém pontuar não contam.
- **Empate:** o dia conta para todos os empatados; na linha do tempo, trechos empatados aparecem listrados.
- **Período:** trecho seguido em que o jogador está entre os líderes, sozinho ou empatado. "Vezes" = número de períodos. O maior período de cada um fica destacado na tabela.
- **Cards:** líder atual (há quantos dias e desde quando), maior período na frente e trocas de líder (`trechos - 1`).
- **Tabela:** só quem já liderou sozinho, ordenada por dias; cada um ganha uma cor (`CORES_LIDERES`), usada na linha do tempo e no anel do avatar. Quem só liderou empatado entra na contagem do rodapé.
- `rotas.com_nomes_lideranca` acrescenta nomes e converte datas para `YYYY-MM-DD` (template e JSON).

## Regras de negócio

- Ordenação do ranking (`consultas.TIPOS_RANKING`): `tipo=pontos` → `pontos DESC, acertos DESC` (igual a `/listar_usuarios`); `tipo=acertos` → `acertos DESC, pontos DESC`. O `/ranking_quack_bet` do bot não tem desempate, então empates podem aparecer em ordem diferente.
- No jogador, "melhor sequência" conta jogos finalizados seguidos em ordem cronológica; um jogo conta como acertado se **algum** palpite do usuário nele estiver certo.
- "Times favoritos" contam palpite `1` como aposta no mandante e `2` no visitante; empate não conta.
- Templates usam `autoescape`, então nomes do Discord com HTML são escapados.

---

## Pontos de atenção

1. **Gráfico x total oficial:** o gráfico é recalculado a partir de `palpites`; a tabela usa `usuarios.pontos`/`usuarios.acertos`. Ajustes manuais (ex.: `atualizar_usuario`) aparecem só no total, então o fim da linha pode não bater com o ranking. Caso já visto: a diferença do usuário `1488551814600196276` vinha dos pontos da conta antiga `791801985857749025`, somados à mão. Em 28/11/2026 os palpites da conta antiga foram movidos para a nova e a conta antiga foi removida de `usuarios`, e os valores passaram a bater.
2. **Bot e site no mesmo processo:** reiniciar o bot derruba o site. Um erro numa página não derruba o bot (o aiohttp trata a exceção por requisição).
3. **Cache por processo:** fica em memória e é perdido ao reiniciar o bot. Não há invalidação quando o bot grava; os dados ficam desatualizados até `SITE_CACHE_SECONDS`.
4. **`/jogos` sem paginação:** lista todos os jogos, do mais distante para o mais próximo. Em 2027 a temporada inteira (380) é catalogada de uma vez: os próximos jogos ficam no fim, e o card "Em andamento" conta também os apenas cadastrados.
5. **Sem login:** qualquer pessoa com o link vê nomes, avatares, palpites e os votos das votações fechadas da tierlist (na página "Votos" e no modal dos times). No Ranking da Tierlist, a API também expõe nome, ID e acertos de quem votou.
6. **`on_ready` repetido:** numa reconexão, `load_commands` tenta recarregar as extensões e falha no primeiro Cog já carregado (erro impresso). O servidor não sobe duas vezes.
7. **IP atrás do proxy:** o limite assume que o proxy da Square Cloud adiciona o IP do cliente ao `X-Forwarded-For`. Se ele não enviar o cabeçalho, todos os visitantes compartilham o IP do proxy e o limite passa a valer para o site inteiro (60 acessos/min no total). Sem proxy, um cliente pode forjar o cabeçalho e escapar do limite. Conferir depois do deploy; `SITE_LIMITE_POR_MINUTO=0` desliga o limite.
8. **Pontos da Copa fora do banco:** a tabela `PONTOS_POR_RODADA` de `consultas_copa.py` foi deduzida dos pontos salvos. Se `usuarios.pontos` da Copa for ajustado à mão, o gráfico e os pontos pagos por jogo deixam de bater com o total oficial.
11. **Cache da projeção:** uma entrada por temporada (`("projecao", temporada)`) com todos os clubes e gráficos; as demais chaves do Brasileirão também incluem a temporada. Banco ausente não é guardado em cache, então cada acesso tenta abrir o banco de novo (consulta barata). Na página "Votos" há uma entrada por votação (`("votos", temporada, votacao_id)`), então um placar novo pode demorar até `SITE_CACHE_SECONDS` para mudar os verdes; a tela de uma pessoa consulta também as outras votações fechadas, para montar o seletor. O Ranking da Tierlist pode ficar até `SITE_CACHE_SECONDS` atrás do `/ranking_quack_bet`, inclusive no estado "Nenhuma votação fechada".
9. **Palpites abertos e o Discord:** a leitura das reações fica no cache da página, então cada jogo aberto gera no máximo uma leitura no Discord por `SITE_CACHE_SECONDS`. Com `SITE_CACHE_SECONDS=0`, cada acesso consulta o Discord. Uma falha de leitura também fica no cache até expirar. Na lista `/jogos`, as colunas 1/E/2 dos jogos abertos continuam 0 (não consultam o Discord).
12. **Virada de temporada manual:** `TEMPORADAS_BRASILEIRAO`, `COMPETICOES` (textos de situação), `TEMPORADA_QUACK_BET` e `TEMPORADA_TIERLIST` (`bancos.py`) são trocados à mão e juntos. O aviso `[temporadas] AVISO` é só no log, e não confere os textos de situação.
17. **Duas origens para a rodada:** a Projeção lê o JSON, e as demais telas leem o banco. Antes do `/sincronizar_rodadas`, a página do time mostra a rodada de jogos que `/jogos` ainda mostra sem.
15. **Horário provisório:** `/jogos`, `/api/jogos` e o histórico do jogador mostram o horário do banco sem indicar se a ESPN já o confirmou; só `/jogo/{id}` e a API do jogo indicam. Depois de reiniciar o bot, os jogos com status 0 aparecem como "horário a definir" nessas duas até a primeira sincronização dar certo. Se o `partida_id` de um jogo mudar na sincronização, o link antigo `/jogo/{id}` passa a dar 404. O mesmo vale para o jogo [apagado por adiamento](quack_bet_aposta.md#jogos-adiados) e ainda sem nova data.
13. **Links de 2026 sem prefixo quebram:** `/jogo/{id}`, `/jogador/{id}`, `/projecao/{id}` compartilhados antes da mudança agora procuram no Brasileirão 27 (decisão: 404, sem redirecionamento). IDs do Cartola (2026) e da ESPN (2027) não coincidem em `/projecao/{clube_id}`.
14. **Erros em texto puro:** só o 404 e o 429 usam `erro.html`/JSON. Método não permitido (405, ex.: `POST /jogos`) e erro interno (500) seguem com a resposta padrão do aiohttp, em texto puro, inclusive em `/api/...`.
16. **Modal dos times:** o critério de desempate de `projecao.calcular_consenso` está repetido em `consultas_projecao.achar_empate` e no texto da regra em `_votos_time.html`; quem mudar um precisa mudar os outros. A página cresce com o número de votantes, porque a lista de cada time vai no HTML. O modal não tem link próprio nem entrada no histórico. O card da tierlist só mostra times que aparecem em `partidas`, mas o empate considera todos os da tierlist.
