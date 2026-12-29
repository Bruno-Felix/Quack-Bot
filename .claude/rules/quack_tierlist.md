---
paths:
    - 'commands/quack_tierlist.py'
    - 'src/quack_tierlist/**'
    - 'src/quack_bet/resultados.py'
    - 'src/site/consultas_projecao.py'
    - 'src/site/templates/projecao.html'
    - 'src/site/templates/projecao_clube.html'
    - 'src/site/templates/votos.html'
    - 'src/site/templates/_tierlist_estilo.html'
    - 'src/site/templates/_votos_time.html'
    - 'src/site/templates/_acerto_estilo.html'
    - 'src/site/templates/ranking_tierlist.html'
    - 'src/site/templates/_seletor_ranking.html'
    - 'src/utils/links_site.py'
    - 'src/utils/texto.py'
    - 'src/data/times_br.json'
    - 'src/data/times_br_2027.json'
    - 'src/utils/clubes_br.py'
    - 'src/utils/bancos.py'
    - 'src/utils/rodadas_br.py'
    - 'src/data/rodadas_br_2027.json'
---

# Quack Tierlist (projeção do Brasileirão)

**Arquivo:** `commands/quack_tierlist.py` (Cog `QuackTierlist`)
**Lógica/dados:** `src/quack_tierlist/projecao.py` (regras, consenso, projeção; funções puras), `src/quack_tierlist/tierlist_banco.py` (banco), `src/quack_tierlist/marcas.py` (marcas de acerto do voto de cada pessoa; funções puras), `src/quack_tierlist/ranking.py` (Ranking da Tierlist; funções puras) e `ranking_consulta.py` (leitura dele, usada por bot e site), `src/quack_tierlist/endpoints_espn.py` (API da ESPN, fonte dos jogos), `src/utils/clubes_br.py` (clubes por temporada) · bancos `data/quack_bet/quack_bet_{ano}_br_tierlist.db`, **um por temporada** (`bancos.caminho_tierlist(ano)`)
**Site:** páginas `/projecao` e `/projecao/{clube_id}` (Brasileirão 27) e `/2026/projecao...`, e a página "Votos" em `/projecao/votos...`, só a partir de 2027; o [Ranking da Tierlist](#ranking-da-tierlist) em `/?tipo=tierlist`, também só a partir de 2027 (ver [site.md](site.md))

`src/quack_tierlist/endpoints_partidas.py` (API do Cartola, usada até 2026) continua no repositório, mas **não é mais chamada**.

No início do Brasileirão e a cada 10 rodadas, os membros distribuem os 20 times em tiers. A média dos votos forma a **tierlist do servidor**, e uma regra de pontos por partida dá a **projeção** de cada time, comparada com os pontos reais.

## Banco por temporada

Cada ano tem o seu arquivo: `quack_bet_2026_br_tierlist.db` e `quack_bet_2027_br_tierlist.db`, em `data/quack_bet/` (padrão e demais bancos em [arquitetura.md](arquitetura.md#bancos-de-dados)). `bancos.TEMPORADA_TIERLIST` (hoje 2027) é a **temporada ativa**: só o banco dela aceita escrita (sincronização, abrir, votar e fechar votação). Os outros anos são **somente leitura**.

- **2026 está congelada.** O banco de 2026 guarda a tierlist oficial (votação 1, usuário `teste`, `fechada_em` = `2026-01-01`, 20 clubes) e as 380 partidas do Cartola. O bot nunca o altera.
- **2027** tem votação normal: o `setup_tierlist_database()` cria só o banco da temporada ativa, no start.
- Outro ano é aberto por `bancos.conectar_somente_leitura`, que nunca cria o arquivo. `salvar_partidas` e `abrir_votacao` de outro ano levantam `ValueError`.
- `get_tierlist_atual(temporada)` e `contar_votantes(votacao_id, temporada)` devolvem `None` **só** quando o arquivo da temporada não existe. Outro `sqlite3.OperationalError` (ex.: tabela ausente) é impresso (`[tierlist_banco] erro em ...`) e propagado.
- `votacao_id` reinicia em cada arquivo; use sempre com a temporada.
- Saíram `get_temporadas`, `get_temporada_atual` e a checagem de ID entre temporadas (com um arquivo por ano, não há mistura).

## Regras

**Tiers fixos:** 3-5-5-5-2 (`TAMANHOS_TIERS`), com os nomes de `NOMES_TIERS`: Briga pelo título, Libertadores, Meio de tabela, Briga p/ não cair, Lanternas.

**Pontos previstos por partida** (`pontos_previstos(tier_casa, tier_visitante)`), pela distância entre os tiers:

| Distância | Resultado previsto |
|---|---|
| 0 (mesmo tier) | empate, 1 ponto para cada |
| 1 ou 2 | vence o mandante (3 x 0) |
| 2, tier 1 x tier 3 (exceção) | o tier 1 vence em casa e empata fora |
| 3 ou 4 | vence o melhor (menor tier), em casa ou fora |

A regra foi escolhida com os dados do Brasileirão 2026, usando a tierlist 3-5-5-5-2 montada a partir da tabela final. Sem a exceção, o erro médio é de 2,7 pontos por time (projeção 76 / 59 / 53 / 44 / 32 por tier). Com a exceção, sobe para 2,8 (81 / 59 / 47 / 44 / 32), contra a média real de 76 / 58 / 50 / 43 / 29. A exceção foi adotada para evitar a "derrota prevista" do tier 1 fora de casa contra o tier 3. Aplicar a mesma exceção a todos os tiers (tier 2 x 4, tier 3 x 5) foi testado e descartado: erro médio de 5,8. Também foram testadas regras otimizadas (gerais por distância, com exceções e uma regra por par de tiers, até 2,35 de erro em 2026), mas no teste fora da amostra (escolher a regra num turno e medir no outro) todas erraram mais que a atual, então ficou a atual.

**Consenso** (`calcular_consenso`): média do tier de cada clube nos votos, ordenada da menor para a maior. Desempate: mais votos no tier 1, depois no 2, e assim por diante, e por fim o nome. A lista ordenada é fatiada em 3-5-5-5-2. Clube sem voto vai para o fim. O site repete esse desempate para explicar empates no modal dos times (ver Pontos de atenção).

**Qual tierlist vale** (`tierlist_vigente`): jogo disputado usa a última tierlist fechada até a data do jogo (jogos anteriores à primeira tierlist usam a primeira). Jogo futuro usa a tierlist mais recente.

**Medidas de cada clube** (`calcular_projecao`):

| Medida | Cálculo |
|---|---|
| Realizado | pontos reais (3/1/0) nos jogos com placar |
| Projetado até agora | soma dos pontos previstos nos jogos disputados |
| Diferença | realizado − projetado até agora |
| Projeção final | realizado + pontos previstos nos jogos que faltam |
| Simulação final | realizado ÷ jogos disputados × total de jogos (aproveitamento atual estendido) |
| Posição | real: pontos, vitórias, saldo, gols pró. Projetada e simulada: pelo valor; empate segue a posição real |

Sem tierlist fechada, as medidas de projeção ficam `None`; realizado e simulação continuam calculados.

**Calendário incompleto** (`completar_calendario`): o Brasileirão é turno e returno, então cada clube recebe cada adversário uma vez. Antes de calcular, os confrontos (casa, fora) que ainda não estão em `partidas` entram como jogos futuros "a definir" (`partida_id`, `rodada` e `partida_data` = `None`, `a_definir: true`, no fim da lista do clube). Assim a projeção final e a simulação valem para os 38 jogos mesmo que o Cartola só publique a rodada atual. Quando a rodada é publicada, o jogo real entra na sincronização e o virtual deixa de ser gerado. Em 2027, o site preenche a `rodada` vazia (dos jogos reais e dos "a definir") pela tabela da CBF, só na leitura ([site.md](site.md#acesso-aos-dados)); os "a definir" continuam no fim da lista, então as rodadas podem aparecer fora de ordem.

## Marcas de acerto (voto de cada pessoa)

Só em votações **fechadas** e a partir de 2027 (`marcas.PRIMEIRA_TEMPORADA_VOTOS`). `marcas.calcular_marcas` é a regra única do bot (`/tierlist pessoa`) e do site (página "Votos"). Nada é gravado: tudo é calculado na leitura, a partir de `votos`, `tierlists` e `partidas`.

**Tier real:** posição do time na tabela, fatiada em 3-5-5-5-2 (1º–3º, 4º–8º, 9º–13º, 14º–18º, 19º–20º). A tabela vem de `projecao.calcular_projecao` sobre os jogos que contam (pontos, vitórias, saldo, gols pró e, por fim, ID do clube) e só existe quando os **20 times** têm ao menos um jogo que conta.

Cada time do voto pode ter até duas marcas:

| Marca | Acerta quando o tier do voto é igual a | Quando existe |
|---|---|---|
| 🟢 Verde ("agora") | tier na tabela atual | os 20 times têm ao menos um jogo com placar |
| 🟡 Amarelo ("no fechamento") | tier na tabela do fechamento | os 20 times já tinham ao menos um jogo encerrado no fechamento |
| 🔵 Azul ("igual ao servidor") | tier da tierlist do servidor naquela votação | todos os outros casos |

- Amarelo e azul são a **marca fixa** da votação: cada votação tem um ou outro, nunca os dois. O verde acompanha a tabela atual em todas as votações fechadas.
- **Jogo encerrado no fechamento:** tem placar e começou pelo menos 2h30 antes de `fechada_em` (`marcas.DURACAO_JOGO`), porque o banco não guarda a hora do término.
- **Placar:** acertos sobre os 20 times, um número por marca, sem somar.
- **Ranking:** verde primeiro e marca fixa no desempate; sem verde, vale só a marca fixa. Empate nos dois divide a posição (1, 2, 2, 4). A ordem alfabética entre empatados é aplicada pelo site.
- A tierlist do servidor não é participante do ranking.
- O site usa a mesma tabela (`marcas.tiers_da_tabela`) para dizer, na página do time, se ele está no lugar certo, acima ou abaixo do tier da tierlist do servidor, inclusive em 2026. As marcas na tabela da Projeção, só a partir de 2027, estão [abaixo](#times-no-tier-projeção).

**Leituras no banco** (`tierlist_banco`): `get_votacoes_fechadas(temporada)` (mais recente primeiro) e `get_dados_votacao(temporada, votacao_id)` (`None` se a votação não existe, está aberta ou é de outra temporada). As duas abrem sempre em **somente leitura**, inclusive na temporada ativa. Temporada anterior a 2027 ou arquivo ausente é "sem dados", sem abrir nem criar o banco; `sqlite3.Error` é impresso e propagado (o site responde 500).

### Times no tier (Projeção)

A página `/projecao` (só 2027 em diante) usa a mesma divisão do **tier real** para marcar a tierlist **do servidor**, e não os votos de cada pessoa. `consultas_projecao.marcar_no_tier` compara o `tier` de cada time (última tierlist fechada) com `marcas.tiers_da_tabela(partidas)`, a tabela atual.

- `no_tier` (por time): verdadeiro quando a posição atual está na faixa do tier.
- `acertos_servidor`: total de times no tier (pode ser 0).
- Sem tierlist fechada, ou enquanto os 20 times não têm ao menos um jogo com placar, os dois ficam `None`.
- Calculado na leitura, sem gravar. O bot não mostra essas marcas. Exibição em [site.md](site.md#times-no-tier-na-projeção).

## Ranking da Tierlist

Acertos de tier de cada pessoa somados ao longo da temporada. Aparece no `/ranking_quack_bet` ([quack_bet.md](quack_bet.md#ranking-da-tierlist)) e no site e na API ([site.md](site.md#ranking-da-tierlist)). Só existe a partir de 2027 (`marcas.PRIMEIRA_TEMPORADA_VOTOS`). Nada é gravado: tudo é calculado na leitura.

**Cálculo:** `ranking.montar_ranking` (função pura). `ranking_consulta.get_ranking_tierlist(temporada)` faz as leituras e é a única entrada do bot e do site; devolve o resultado sem nomes, e `ranking.ordenar_por_nome` ordena os empatados depois que quem exibe busca os nomes.

**Quem entra:** quem votou em pelo menos uma votação **fechada** da temporada, mesmo sem nenhum palpite no Quack Bet. Votos de votação aberta não entram.

**Ciclos:** um por votação fechada, na ordem de `fechada_em` (depois `id`).

- O ciclo N compara o voto da votação N com a tabela no fechamento da votação N+1 (`marcas.jogos_encerrados`: jogos com placar iniciados pelo menos 2h30 antes).
- O último ciclo compara com a tabela atual.
- A tabela só vale quando tem exatamente os 20 clubes do cadastro, todos com jogo (tiers por `marcas.tiers_da_tabela`).

| Situação do ciclo | Quando | Efeito |
|---|---|---|
| `terminado` | ciclo com tabela; o último, só com a temporada encerrada | soma no total |
| `parcial` | último ciclo, com a temporada em andamento | já soma no total e muda a cada jogo |
| `sem_tabela` | no fechamento seguinte, algum time ainda sem jogo | fora do total, do erro e do máximo (`acertos` e `erro` = `None`) |

**Acerto e erro:** acerto é um time com o tier votado igual ao tier real. Erro é a soma, nos 20 times, da distância entre o tier votado e o real. Quem não votou num ciclo com tabela leva 0 acertos e o erro máximo, **40** (`ranking.ERRO_MAXIMO`, calculado de `TAMANHOS_TIERS`); o mesmo vale no início x fim.

**Início x fim:** o voto da **primeira** votação fechada contra a tabela atual. É sempre calculado, mas só entra no total, no erro e no máximo com a temporada encerrada. Antes disso, o site e a API o mostram como prévia; o comando do Discord não o cita. Com uma só votação fechada e a temporada encerrada, a mesma comparação conta duas vezes (no ciclo e no início x fim).

**Total, máximo e posição**

- Total e erro somam os ciclos com tabela e, com a temporada encerrada, o início x fim.
- Máximo = 20 por ciclo com tabela, mais 20 no encerramento (4 votações: 80; encerrada: 100).
- Ordem: maior total e, no empate, menor erro. Empate nos dois divide a posição (1, 2, 2, 4), em ordem alfabética sem diferenciar acentos nem maiúsculas (`utils.texto.chave_alfabetica`).

**Encerramento:** quem decide é o banco do **Quack Bet** da mesma temporada, lido por `quack_banco.get_status_por_confronto`. Os jogos são casados por mandante x visitante, nunca por `partida_id`. Entre os 380 confrontos dos 20 clubes, é preciso que:

1. todo confronto que está no Quack Bet tenha status 3 (finalizado) ou 4 (arquivado); com mais de uma linha, todas precisam estar assim;
2. no máximo **10** confrontos estejam fora do Quack Bet (`LIMITE_FORA_DO_QUACK_BET`; é o caso dos adiados que o bot apagou);
3. todo confronto com status 3 tenha placar no banco da tierlist (gravado pelo [registro do resultado](quack_bet_aposta.md#registro-do-resultado)). Arquivado sem placar não segura o encerramento.

Sem o arquivo ou a tabela `jogos` do Quack Bet, ou com ela vazia, o ranking funciona e a temporada não encerra. `jogos_sem_placar` só é maior que zero quando o placar é a única coisa que falta. O encerramento não é gravado: se um jogo apagado voltar ao Quack Bet com outro status, o ranking volta a ser parcial.

**Destaques** (só com a temporada encerrada; cada um pode ter mais de uma pessoa):

- **Maior soma:** quem está na posição 1.
- **Melhor previsão inicial:** mais acertos no início x fim e, no empate, menor erro, só entre quem votou na primeira votação.

**Estado geral**

| `estado` | Quando |
|---|---|
| `sem_votacao` | sem votação fechada, sem o arquivo da tierlist ou temporada anterior a 2027 |
| `aguardando_times` | há votação fechada, mas a tabela atual não tem os 20 times; ranking vazio |
| `em_andamento` | há tabela e a temporada não encerrou |
| `encerrada` | as três condições do encerramento |

**Leituras:** `tierlist_banco.get_dados_ranking(temporada)` lê as votações fechadas, os votos e todas as partidas, sempre em somente leitura (`None` antes de 2027 ou sem o arquivo). Com pelo menos uma votação fechada, `quack_banco.get_status_por_confronto` lê os status do Quack Bet, também em somente leitura, e os clubes vêm do JSON da temporada. Os dois bancos nunca ficam abertos ao mesmo tempo. Erro do SQLite (inclusive banco travado) é impresso e propagado.

## Clubes por temporada

`src/utils/clubes_br.py`: `TIMES_POR_TEMPORADA` liga cada ano a um JSON e `get_clube(clube_id, temporada)` devolve o clube (`nome`, `abreviacao`, `id`, `emoji`) ou `None`.

| Temporada | Arquivo | IDs |
|---|---|---|
| 2026 | `src/data/times_br.json` | Cartola |
| 2027 | `src/data/times_br_2027.json` | ESPN |

`clubes_da_temporada(temporada)` devolve todos os clubes do JSON da temporada. É a fonte da lista de clubes da votação (`tierlist_banco.get_clubes_temporada`, ordenada por nome, usada por `/tierlist_votar` e pelo consenso em `fechar_votacao`): **não lê a tabela `partidas`**, então votar não depende da sincronização com a ESPN. Em 2026 os 20 IDs do JSON são os mesmos dos jogos do banco congelado.

`nome_clube(id, temporada)` devolve o nome ou `Clube {id}`, e `titulo_confronto(casa, visitante, temporada)` monta o título dos embeds do Quack Bet. Ano sem entrada usa o mais recente anterior; sem ano (`None`), usa 2026. O JSON é lido uma vez e guardado em `lru_cache`; não há `try/except`, então arquivo ausente ou JSON inválido gera erro. O 2027 usa nomes e siglas de 2026, e os 20 clubes têm `emoji` cadastrado. Um clube com `emoji` vazio (`""`) fica sem escudo no site (o macro `escudo` desenha um escudo vazado tracejado) e sem emoji no Discord. O Quack Bet e o site usam o mesmo cadastro, pela temporada de cada jogo.

**ID de um emoji:** envie `\:nome:` no Discord (com a barra invertida), num servidor que tenha o emoji. A mensagem mostra `<:nome:ID>`, o texto completo que vai no campo `emoji`. O bot usa o texto inteiro, e o site usa o ID para baixar o escudo.

## Jogos (sincronização com a ESPN)

`endpoints_espn.get_partidas_espn(temporada)` faz **uma** requisição a `/apis/site/v2/sports/soccer/bra.1/scoreboard` (`CAMINHO_SCOREBOARD`; `dates=<ano>`, `limit=500`) com cabeçalhos de navegador (`CABECALHOS`: User-Agent Chrome, Accept, Accept-Language), porque a CDN da ESPN pode responder 403 a servidores. O host é `site.api.espn.com`; `_buscar_scoreboard` tenta `site.web.api.espn.com` (mesmo JSON, `HOSTS_ESPN`) só quando o primeiro responde 403. Outros erros HTTP sobem por `raise_for_status`; 403 nos dois hosts levanta `RuntimeError` ("a ESPN recusou a conexão (403) a partir deste servidor, nos dois endereços da API"). Resposta sem jogos levanta `ValueError`. A busca fica em `buscar_eventos_espn(temporada)` e a conversão em `montar_partida(evento)`, ambas também usadas pelo Quack Bet ([quack_bet_aposta.md](quack_bet_aposta.md#origem-dos-dados--api-da-espn)). O Quack Bet não trata os eventos adiados (`STATUS_POSTPONED`) como jogos (deles, só usa o confronto, para saber quais jogos estão adiados sem data); já `get_partidas_espn` não os ignora. Cada evento vira uma partida:

- `partida_id` e IDs dos clubes são os da ESPN (inteiros);
- `partida_data`: data UTC convertida para `America/Sao_Paulo`;
- `rodada` = `None` (a ESPN não informa);
- placar só entra com o jogo `encerrado`: `status.type.completed` **e** `STATUS_FULL_TIME` (tempo normal; W.O., prorrogação ou interrupção não contam). Placar ausente ou que não seja número inteiro vira `None`, sem derrubar a sincronização.

`TEMPORADA_TIERLIST` (em `src/utils/bancos.py`, hoje 2027) define a temporada sincronizada, a aberta em `/tierlist_abrir` e o banco com escrita. **Trocar à mão a cada temporada.** Um jogo é "disputado" quando tem placar.

`tierlist_banco.salvar_partidas(temporada, partidas, controlados)` faz upsert por `partida_id`, atualizando data e placar, numa transação (`rollback` em erro). Só grava na temporada ativa (outra → `ValueError`). Como cada ano tem o seu banco, não há mais checagem de `partida_id` entre temporadas.

**Quem grava o placar** depende do jogo no Quack Bet, pelo confronto:

| Situação do confronto | Placar na projeção |
|---|---|
| Status 1, 2 ou 3 (**controlado**) | A sincronização nunca grava, altera nem apaga. Só o [registro do resultado](quack_bet_aposta.md#registro-do-resultado) grava (status 2 → 3). Data e horário continuam atualizando |
| Status 0, 4 ou fora do Quack Bet | A ESPN grava, corrige e retira. Jogo encerrado com placar inválido mantém o anterior |

- `controlados` vem de `quack_banco.get_confrontos_controlados(temporada)`, lido em somente leitura no banco de palpites do mesmo ano, depois de baixar os dados e antes de gravar. Só a ausência do arquivo significa "nenhum"; outra falha **cancela a sincronização** da projeção.
- Uma linha com placar não muda de confronto: se a ESPN reaproveitar o ID dela em outro jogo, atualiza a linha que o outro confronto já tem, ou não grava (log).
- A sincronização não grava placar numa segunda linha de um confronto que já tem (log).

Roda:
- a cada hora, aos `:15`, pelo agendador (`QuackTierlist.sincronizar_partidas`, que só imprime os erros);
- em `/tierlist_sincronizar`;
- em `/tierlist_abrir`, se o banco ainda não tem jogos da `TEMPORADA_TIERLIST` (falha não impede a abertura; ver o comando).

`sincronizar()` devolve `(temporada, baixados, total no banco, ids de clubes sem cadastro)`.

A lista de jogos não vem da tabela `jogos` do Quack Bet, e sim da ESPN. Já o placar de um jogo com palpites entra junto com o resultado do Quack Bet, seja o automático, seja o manual, então os dois não divergem.

**Rodada atual** (`get_rodada_atual`): com `rodada` nos jogos (2026), é a seguinte à última disputada. Sem rodada (ESPN), estima `disputados // JOGOS_POR_RODADA + 1`, limitada a `RODADAS_TEMPORADA` (constantes 10 e 38 em `tierlist_banco.py`).

## Comandos

| Comando | Quem | Fluxo |
|---|---|---|
| `/tierlist_votar` | todos | Mensagem privada passo a passo: um menu por tier com os clubes que sobraram (`min_values = max_values` = tamanho do tier). Escolher no menu **não avança sozinho**: a escolha fica marcada (`SelectOption(default=True)`, guardada em `pendente`) e pode ser trocada; o botão **Avançar ➡️** leva ao próximo tier e só fica ativo com exatamente os N times do tier. **Voltar** devolve o tier anterior com os times já marcados (e Avançar ativo), inclusive a partir da tela de confirmação (volta ao tier 4); descarta a escolha pendente do tier atual. **Recomeçar** limpa escolhas e escolha pendente. O tier 5 é completado sozinho e o botão Confirmar voto aparece depois do tier 4. Na mensagem privada (escolha pendente e tiers já escolhidos) e no voto público, os clubes de cada tier saem em ordem alfabética pelo nome, sem diferenciar acentos nem maiúsculas; clube fora do cadastro entra na ordem como "Clube {id}". Confirmar valida (`validar_tiers`) e grava, substituindo o voto anterior do usuário na mesma votação. Só quem abriu a view pode usá-la; timeout de 10 min. **Voto público:** depois de gravar, o bot posta no canal onde o comando foi usado um embed **público** (`embed_voto`) com título "🗳️ Voto de {display_name} · Brasileirão {ano} · rodada {N} {emoji}" (ou "Voto atualizado de ..." se a pessoa já tinha votado na votação; `ja_votou_agora` consulta `usuario_ja_votou` na confirmação e, se falhar, usa o valor de quando a view abriu), os 5 tiers da pessoa (sem média) e o avatar como miniatura. Cada revoto gera nova postagem. Se não conseguir postar (`discord.HTTPException` ou canal indisponível), o voto continua salvo, o erro vai para o log e a pessoa recebe em privado "✅ Voto registrado, mas não consegui postar no canal." Votação encerrada (`ValueError` em `salvar_voto`): nada é postado. Precisa de "Enviar mensagens" e "Inserir links" no canal. Exige votação aberta e exatamente 20 clubes no JSON da temporada; senão responde "Confira o cadastro em src/data/{arquivo}" |
| `/tierlist [temporada] [pessoa]` | todos | Sem `pessoa`: embed com a última tierlist fechada da temporada (padrão: `TEMPORADA_TIERLIST`; outro ano, como `temporada:2026`, é só leitura; escudo, nome, média). O aviso de votação aberta só aparece se ela for da mesma temporada, e não mostra a contagem de votos se não conseguir lê-la (sem "(None votos)"). Sem tierlist ou sem o arquivo do ano: "Ainda não há tierlist fechada em {ano}". Com `pessoa`: voto dela com marcas (ver [abaixo](#tierlist-pessoa)) |
| `/tierlist_abrir [rodada]` | admin | Abre a votação (só uma aberta por vez). Abre para `TEMPORADA_TIERLIST`; `rodada` padrão = `get_rodada_atual` (1 se não há jogos). Se o banco não tem jogos, tenta sincronizar; se falhar, imprime `Tierlist: erro ao sincronizar partidas na abertura: ...` no log e **abre mesmo assim**, e a resposta do comando leva, junto do embed, o aviso "⚠️ Não consegui baixar os jogos da ESPN (...)" (a projeção aparece depois, com `/tierlist_sincronizar`). Responde com um embed e o repete no canal `QUACK_BOT_CHANNEL_ID`, se for outro canal (esse canal recebe só o embed). Com a variável vazia ou o canal inexistente, a votação abre sem o aviso no canal |
| `/tierlist_fechar` | admin | Calcula o consenso, grava em `tierlists` e marca a votação como fechada (`fechada_em` = agora). Sem votos, a votação continua aberta |
| `/tierlist_sincronizar` | admin | Sincroniza os jogos pela ESPN e responde com baixados e total da temporada. Avisos: clubes sem cadastro no JSON da temporada (`arquivo_times(temporada)`; aparecem como "Clube ID"); total acima de 380 jogos (`TOTAL_JOGOS_TEMPORADA`), indício de duplicados por troca de ID; `ValueError` → "Sincronização cancelada" |

Os títulos dos embeds e da votação trazem o ano ("Tierlist do Brasileirão 2027 · rodada N"). Os clubes mostrados usam o cadastro da temporada da votação/tierlist.

### `/tierlist pessoa`

`pessoa` é um `discord.User`, então aceita quem já saiu do servidor. A resposta é pública (`resposta_tierlist_pessoa`), não passa por `get_votacao_aberta` e não mostra o aviso de votação aberta.

1. Temporada anterior a 2027: "A tierlist por pessoa só existe a partir de 2027."
2. Usa **só a última votação fechada**. Sem nenhuma: "Ainda não há votação de tierlist fechada em {ano}."
3. Se a pessoa não votou nela: aviso com o nome, sem buscar votação anterior e sem mencionar ninguém.
4. Embed "Tierlist de {nome} · Brasileirão {ano} · rodada N" (sem rodada gravada, "votação de {data do fechamento}"): data do fechamento, placar, legenda, os 5 tiers da pessoa (clubes em ordem alfabética, com as marcas em símbolo e texto) e o avatar como miniatura. Sem verde, o placar mostra só a marca fixa, e a legenda diz quando o verde aparece.
5. **Link "Ver no site"** (`{SITE_URL}/projecao/votos/{votação}/{pessoa}`, sem barra duplicada): só com `SITE_URL` começando por `http://` ou `https://` e a temporada igual a `TEMPORADA_TIERLIST`. Fora disso o embed sai sem link.

## Tabelas (cada banco `quack_bet_{ano}_br_tierlist.db`)

| Tabela | Colunas |
|---|---|
| `partidas` | `partida_id` (PK), `temporada`, `rodada`, `partida_data`, `clube_casa_id`, `clube_visitante_id`, `placar_casa`, `placar_visitante`, `atualizado_em` |
| `votacoes` | `id`, `temporada`, `rodada_referencia`, `aberta_em`, `fechada_em`, `status` (`aberta`/`fechada`) |
| `votos` | `votacao_id`, `user_id`, `clube_id`, `tier`, `votado_em` (PK: votação, usuário, clube) |
| `tierlists` | `votacao_id`, `clube_id`, `tier`, `media`, `posicao` (consenso congelado no fechamento) |

Schema criado no `__init__` do Cog (`setup_tierlist_database`). Datas em `YYYY-MM-DD HH:MM:SS`, horário de Brasília.

## Site

**Leituras** (`consultas_projecao.gerar_leituras`): frases automáticas na página do clube, calculadas só com os jogos disputados (HTML montado com `markupsafe.Markup`, nomes escapados):

| Leitura | Conteúdo | Quando aparece |
|---|---|---|
| Resumo | realizado x projetado até agora, para o tier do clube | com tierlist |
| Por tier do adversário | tier com maior saldo positivo e com maior saldo negativo (real − previsto) | com tierlist |
| Casa x fora | real x previsto em cada mando | com tierlist |
| Surpresas | vitórias com derrota prevista (com link do adversário) | com tierlist |
| Tropeços | derrotas com vitória prevista | com tierlist |
| Fase recente | últimos 5 jogos (sequência V/E/D, real x previsto) | com tierlist e 3+ jogos |
| Melhor e pior momento | pico e vale da diferença acumulada, com jogo e data | com tierlist e 2+ jogos |
| Acerto da regra | jogos com resultado igual ao previsto, e a média de todos os clubes (`acerto_medio_regra`) | com tierlist |
| Projeção x simulação | simulação (aproveitamento, pontos, posição) x projeção final e a diferença entre elas; temporada encerrada → aviso de que já são iguais ao realizado | sempre que há jogos |

Sem jogos disputados, não há leituras e o card não aparece.

`consultas_projecao.get_projecao(temporada)` abre `caminho_tierlist(temporada)` em modo somente leitura e devolve `None` se o arquivo não existe ou não tem jogos **daquela temporada**. Devolve também `primeira_partida` e `tierlists_fechadas`, usados no estado de pré-temporada. Na tierlist exibida (a última fechada), traz o `votacao_id` e, por time, os votos em cada tier, o empate e a situação na tabela, usados no modal dos times e no resumo da página do time (regras e telas em [site.md](site.md#modal-do-time-e-resumo-da-tierlist)). `gerar_leituras` recebe o prefixo da temporada (`""` ou `/2026`) para os links dos adversários. `montar_grafico(clube)` gera as séries do gráfico: eixo com os jogos disputados (por data) e depois os que faltam. Realizado e projetado vão até o último jogo disputado, e projeção final e simulação final partem dele até o fim. Detalhes das páginas em [site.md](site.md).

---

## Pontos de atenção

1. **Comandos de admin sem checagem de permissão**, como os outros do bot.
2. **Temporada nova:** criar o JSON da temporada em `src/data/`, registrá-lo em `TIMES_POR_TEMPORADA` e trocar à mão, juntos na virada, `TEMPORADA_TIERLIST` e `TEMPORADA_QUACK_BET` (`src/utils/bancos.py`), `TEMPORADAS_BRASILEIRAO` e `COMPETICOES` (site). Para os jogos terem rodada, criar também o JSON de rodadas e registrá-lo em `RODADAS_POR_TEMPORADA` (`src/utils/rodadas_br.py`). **Feche a votação aberta antes de trocar `TEMPORADA_TIERLIST`:** a votação aberta fica no banco do ano anterior, que passa a ser somente leitura, e não pode mais ser votada nem fechada. Clube fora do JSON aparece como "Clube {id}", sem escudo.
3. **Temporada padrão do `/tierlist` = `TEMPORADA_TIERLIST`** (fixa no código, não depende do banco). Votação, `/tierlist_votar` e fechamento operam sempre no banco da temporada ativa; trocar `TEMPORADA_TIERLIST` com votação aberta deixa essa votação presa no banco anterior (somente leitura). `/tierlist_votar` usa a temporada gravada na votação aberta.
4. **Sincronização faz 1 requisição por hora à ESPN**, API **não oficial** (pode mudar sem aviso). Se a ESPN trocar o `partida_id` de um jogo, ele fica duplicado em `partidas` do banco da temporada (o antigo não é apagado) e só gera o aviso de mais de 380 jogos. A ESPN não traz rodada: `rodada` fica `None` e `get_rodada_atual` estima pelo nº de jogos disputados. A CDN pode devolver 403 a servidores (como a Square Cloud); os cabeçalhos de navegador e o segundo host mitigam, mas **ainda não foram testados a partir da Square Cloud**. Se o bloqueio for por IP, não resolvem: a votação funciona (clubes vêm do JSON) e a projeção fica sem jogos.
5. **Votação fechada vale a partir do fechamento:** jogos entre a abertura e o fechamento ainda usam a tierlist anterior.
6. **A tierlist oficial de 2026 é a votação de teste:** a votação 1 de `quack_bet_2026_br_tierlist.db` tem `user_id = 'teste'`, a tierlist 3-5-5-5-2 montada com a tabela final de 2026 e `fechada_em` ajustado para `2026-01-01` (decisão: 2026 fica fixada assim). Esse é o arquivo do banco local, que sobe para produção na migração; o `quack_tierlist.db` antigo da produção (só partidas, sem votação) vira `quack_tierlist.db.bak`.
7. **Backup e migração antes do deploy:** a versão com um banco por ano exige o roteiro de migração manual de [arquitetura.md](arquitetura.md#bancos-de-dados). O bot só cria o banco da temporada ativa (`quack_bet_2027_br_tierlist.db`); sem o arquivo de 2026 no lugar, `/tierlist temporada:2026` e `/2026/projecao` dizem que não há tierlist, e o bot não o recria.
8. **Voto público depende de permissão no canal:** sem "Enviar mensagens" ou "Inserir links" onde `/tierlist_votar` foi usado, o voto é gravado mas a postagem falha; só vai ao log e ao aviso privado. Não há canal alternativo, e cada revoto posta de novo (o canal pode acumular embeds da mesma pessoa).
9. **Duas sincronizações com a ESPN:** o Quack Bet cataloga pela ESPN em banco próprio (`quack_bet_2027_br.db`), identificando o jogo pelo confronto e tratando os adiados à parte. A tierlist continua por `partida_id` e sem ignorar adiados, então os jogos (quantidade e datas) podem divergir. O placar dos jogos com palpites é protegido pelo confronto.
10. **A marca fixa não é gravada:** é recalculada a cada leitura. Um placar que chega depois do fechamento, de um jogo iniciado pelo menos 2h30 antes dele, pode mudar os acertos amarelos e até trocar azul por amarelo. Isso inclui jogo interrompido e concluído dias depois com a data original. Correção de um placar antigo também altera a marca. A margem de 2h30 é uma estimativa: um jogo que atrase muito pode contar antes de terminar.
11. **Um time sem jogar segura as marcas:** com uma estreia adiada, ninguém tem verde, a Projeção não marca os times no tier, e as votações fechadas enquanto o time não tinha jogo encerrado ficam azuis (salvo o caso do item 10).
12. **`SITE_URL` é preenchida à mão** no `.env` da produção. Sem ela, `/tierlist pessoa` funciona, mas sem o link.
13. **Desempate repetido no site:** o critério de `calcular_consenso` também está em `consultas_projecao.achar_empate` e no texto da regra em `_votos_time.html`. Quem mudar um precisa mudar os outros.
14. **Jogo com palpites sem resultado fica sem placar:** em status 1 ou 2, projeção, tabela e marcas não contam o jogo até o registro (status 1 que não fecha, até ser arquivado).
15. **Placar antigo com ID trocado:** num jogo não controlado que já tem placar, se a ESPN o publicar com outro ID e outro placar, a linha antiga mantém o dela e não há comando para corrigir.
16. **Linha com ID negativo:** o registro cria uma quando a projeção não tem o confronto e o ID está ocupado por outro. A sincronização seguinte pode gravar uma segunda linha do confronto, sem placar, e o jogo conta a mais na projeção.
17. **Jogo sem resultado segura o encerramento do ranking:** enquanto um jogo do Quack Bet não está em status 3 ou 4, o ranking fica parcial, sem início x fim somado e sem destaques. A ESPN registra o resultado sozinha; quando não consegue, resta o `/registrar_resultado` (status 2) ou o `/arquivar_jogo`. O aviso no canal só cobre o status 2, e o ranking não diz qual jogo falta.
18. **Jogo finalizado sem placar na projeção também segura:** o registro grava os dois bancos juntos, então o fluxo atual não deixa um status 3 sem placar. Ainda pode acontecer com um jogo finalizado pelo comando anterior à #56, sem placar já gravado pela sincronização, ou se o banco da tierlist for restaurado ou alterado sem o dos palpites. O site e o comando mostram quantos placares faltam, mas não há comando que preencha: a sincronização não grava em status 3, o `/registrar_resultado` só aceita status 2 e o `/arquivar_jogo` recusa status 3.
19. **Ciclo terminado pode mudar:** um placar que entra depois do fechamento seguinte, de um jogo iniciado pelo menos 2h30 antes dele, altera a tabela daquele ciclo. Em jogo com status 1 ou 2, o placar só entra pelo registro (ESPN ou mod), mesmo atrasado, e depois não é corrigido. Em status 0, 4 ou fora do Quack Bet, a ESPN grava, corrige e retira o placar.
20. **Votação fechada por engano cria um ciclo** e muda o máximo. Não há comando para desfazer.
21. **Destaques podem mudar depois do encerramento:** se um jogo arquivado for disputado e ganhar placar, a tabela final é recalculada. Se um jogo apagado voltar ao Quack Bet, os destaques somem até ele ser resolvido.
22. **Ranking e "Votos" mostram números diferentes:** "Votos" compara com a tabela atual e com a do fechamento da própria votação; o ranking compara com a do fechamento da votação seguinte.
