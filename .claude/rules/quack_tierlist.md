---
paths:
    - 'commands/quack_tierlist.py'
    - 'src/quack_tierlist/**'
    - 'src/site/consultas_projecao.py'
    - 'src/site/templates/projecao.html'
    - 'src/site/templates/projecao_clube.html'
    - 'src/data/times_br.json'
    - 'src/data/times_br_2027.json'
    - 'src/utils/clubes_br.py'
    - 'src/utils/bancos.py'
---

# Quack Tierlist (projeção do Brasileirão)

**Arquivo:** `commands/quack_tierlist.py` (Cog `QuackTierlist`)
**Lógica/dados:** `src/quack_tierlist/projecao.py` (regras, consenso, projeção; funções puras), `src/quack_tierlist/tierlist_banco.py` (banco), `src/quack_tierlist/endpoints_espn.py` (API da ESPN, fonte dos jogos), `src/utils/clubes_br.py` (clubes por temporada) · bancos `data/quack_bet/quack_bet_{ano}_br_tierlist.db`, **um por temporada** (`bancos.caminho_tierlist(ano)`)
**Site:** páginas `/projecao` e `/projecao/{clube_id}` (Brasileirão 27) e `/2026/projecao...` (ver [site.md](site.md))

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

**Consenso** (`calcular_consenso`): média do tier de cada clube nos votos, ordenada da menor para a maior. Desempate: mais votos no tier 1, depois no 2, e assim por diante, e por fim o nome. A lista ordenada é fatiada em 3-5-5-5-2. Clube sem voto vai para o fim.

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

**Calendário incompleto** (`completar_calendario`): o Brasileirão é turno e returno, então cada clube recebe cada adversário uma vez. Antes de calcular, os confrontos (casa, fora) que ainda não estão em `partidas` entram como jogos futuros "a definir" (`partida_id`, `rodada` e `partida_data` = `None`, `a_definir: true`, no fim da lista do clube). Assim a projeção final e a simulação valem para os 38 jogos mesmo que o Cartola só publique a rodada atual. Quando a rodada é publicada, o jogo real entra na sincronização e o virtual deixa de ser gerado.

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

`endpoints_espn.get_partidas_espn(temporada)` faz **uma** requisição a `/apis/site/v2/sports/soccer/bra.1/scoreboard` (`CAMINHO_SCOREBOARD`; `dates=<ano>`, `limit=500`) com cabeçalhos de navegador (`CABECALHOS`: User-Agent Chrome, Accept, Accept-Language), porque a CDN da ESPN pode responder 403 a servidores. O host é `site.api.espn.com`; `_buscar_scoreboard` tenta `site.web.api.espn.com` (mesmo JSON, `HOSTS_ESPN`) só quando o primeiro responde 403. Outros erros HTTP sobem por `raise_for_status`; 403 nos dois hosts levanta `RuntimeError` ("a ESPN recusou a conexão (403) a partir deste servidor, nos dois endereços da API"). Resposta sem jogos levanta `ValueError`. A busca fica em `buscar_eventos_espn(temporada)` e a conversão em `montar_partida(evento)`, ambas também usadas pelo Quack Bet ([quack_bet_aposta.md](quack_bet_aposta.md#origem-dos-dados--api-da-espn)), que ignora os adiados; `get_partidas_espn` não os ignora. Cada evento vira uma partida:

- `partida_id` e IDs dos clubes são os da ESPN (inteiros);
- `partida_data`: data UTC convertida para `America/Sao_Paulo`;
- `rodada` = `None` (a ESPN não informa);
- placar só entra com `status.type.completed`; jogo não encerrado fica com placar `None`.

`TEMPORADA_TIERLIST` (em `src/utils/bancos.py`, hoje 2027) define a temporada sincronizada, a aberta em `/tierlist_abrir` e o banco com escrita. **Trocar à mão a cada temporada.** Um jogo é "disputado" quando tem placar.

`tierlist_banco.salvar_partidas` faz upsert por `partida_id`, atualizando data e placar. Só grava na temporada ativa (outra → `ValueError`). Como cada ano tem o seu banco, não há mais checagem de `partida_id` entre temporadas. Roda:
- a cada hora, aos `:15`, pelo agendador (`QuackTierlist.sincronizar_partidas`, que só imprime os erros);
- em `/tierlist_sincronizar`;
- em `/tierlist_abrir`, se o banco ainda não tem jogos da `TEMPORADA_TIERLIST` (falha não impede a abertura; ver o comando).

`sincronizar()` devolve `(temporada, baixados, total no banco, ids de clubes sem cadastro)`.

Os jogos não vêm da tabela `jogos` do Quack Bet: os placares da projeção vêm da ESPN, e o resultado do Quack Bet depende do `/registrar_resultado`.

**Rodada atual** (`get_rodada_atual`): com `rodada` nos jogos (2026), é a seguinte à última disputada. Sem rodada (ESPN), estima `disputados // JOGOS_POR_RODADA + 1`, limitada a `RODADAS_TEMPORADA` (constantes 10 e 38 em `tierlist_banco.py`).

## Comandos

| Comando | Quem | Fluxo |
|---|---|---|
| `/tierlist_votar` | todos | Mensagem privada passo a passo: um menu por tier com os clubes que sobraram (`min_values = max_values` = tamanho do tier). Escolher no menu **não avança sozinho**: a escolha fica marcada (`SelectOption(default=True)`, guardada em `pendente`) e pode ser trocada; o botão **Avançar ➡️** leva ao próximo tier e só fica ativo com exatamente os N times do tier. **Voltar** devolve o tier anterior com os times já marcados (e Avançar ativo), inclusive a partir da tela de confirmação (volta ao tier 4); descarta a escolha pendente do tier atual. **Recomeçar** limpa escolhas e escolha pendente. O tier 5 é completado sozinho e o botão Confirmar voto aparece depois do tier 4. Na mensagem privada (escolha pendente e tiers já escolhidos) e no voto público, os clubes de cada tier saem em ordem alfabética pelo nome, sem diferenciar acentos nem maiúsculas; clube fora do cadastro entra na ordem como "Clube {id}". Confirmar valida (`validar_tiers`) e grava, substituindo o voto anterior do usuário na mesma votação. Só quem abriu a view pode usá-la; timeout de 10 min. **Voto público:** depois de gravar, o bot posta no canal onde o comando foi usado um embed **público** (`embed_voto`) com título "🗳️ Voto de {display_name} · Brasileirão {ano} · rodada {N} {emoji}" (ou "Voto atualizado de ..." se a pessoa já tinha votado na votação; `ja_votou_agora` consulta `usuario_ja_votou` na confirmação e, se falhar, usa o valor de quando a view abriu), os 5 tiers da pessoa (sem média) e o avatar como miniatura. Cada revoto gera nova postagem. Se não conseguir postar (`discord.HTTPException` ou canal indisponível), o voto continua salvo, o erro vai para o log e a pessoa recebe em privado "✅ Voto registrado, mas não consegui postar no canal." Votação encerrada (`ValueError` em `salvar_voto`): nada é postado. Precisa de "Enviar mensagens" e "Inserir links" no canal. Exige votação aberta e exatamente 20 clubes no JSON da temporada; senão responde "Confira o cadastro em src/data/{arquivo}" |
| `/tierlist [temporada]` | todos | Embed com a última tierlist fechada da temporada (padrão: `TEMPORADA_TIERLIST`; outro ano, como `temporada:2026`, é só leitura; escudo, nome, média). O aviso de votação aberta só aparece se ela for da mesma temporada, e não mostra a contagem de votos se não conseguir lê-la (sem "(None votos)"). Sem tierlist ou sem o arquivo do ano: "Ainda não há tierlist fechada em {ano}" |
| `/tierlist_abrir [rodada]` | admin | Abre a votação (só uma aberta por vez). Abre para `TEMPORADA_TIERLIST`; `rodada` padrão = `get_rodada_atual` (1 se não há jogos). Se o banco não tem jogos, tenta sincronizar; se falhar, imprime `Tierlist: erro ao sincronizar partidas na abertura: ...` no log e **abre mesmo assim**, e a resposta do comando leva, junto do embed, o aviso "⚠️ Não consegui baixar os jogos da ESPN (...)" (a projeção aparece depois, com `/tierlist_sincronizar`). Responde com um embed e o repete no canal `ESPORTES_CHANNEL_ID`, se for outro canal (esse canal recebe só o embed) |
| `/tierlist_fechar` | admin | Calcula o consenso, grava em `tierlists` e marca a votação como fechada (`fechada_em` = agora). Sem votos, a votação continua aberta |
| `/tierlist_sincronizar` | admin | Sincroniza os jogos pela ESPN e responde com baixados e total da temporada. Avisos: clubes sem cadastro no JSON da temporada (`arquivo_times(temporada)`; aparecem como "Clube ID"); total acima de 380 jogos (`TOTAL_JOGOS_TEMPORADA`), indício de duplicados por troca de ID; `ValueError` → "Sincronização cancelada" |

Os títulos dos embeds e da votação trazem o ano ("Tierlist do Brasileirão 2027 · rodada N"). Os clubes mostrados usam o cadastro da temporada da votação/tierlist.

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

`consultas_projecao.get_projecao(temporada)` abre `caminho_tierlist(temporada)` em modo somente leitura e devolve `None` se o arquivo não existe ou não tem jogos **daquela temporada**. Devolve também `primeira_partida` e `tierlists_fechadas`, usados no estado de pré-temporada. `gerar_leituras` recebe o prefixo da temporada (`""` ou `/2026`) para os links dos adversários. `montar_grafico(clube)` gera as séries do gráfico: eixo com os jogos disputados (por data) e depois os que faltam. Realizado e projetado vão até o último jogo disputado, e projeção final e simulação final partem dele até o fim. Detalhes das páginas em [site.md](site.md).

---

## Pontos de atenção

1. **Comandos de admin sem checagem de permissão**, como os outros do bot.
2. **Temporada nova:** criar o JSON da temporada em `src/data/`, registrá-lo em `TIMES_POR_TEMPORADA` e trocar à mão, juntos na virada, `TEMPORADA_TIERLIST` e `TEMPORADA_QUACK_BET` (`src/utils/bancos.py`), `TEMPORADAS_BRASILEIRAO` e `COMPETICOES` (site). **Feche a votação aberta antes de trocar `TEMPORADA_TIERLIST`:** a votação aberta fica no banco do ano anterior, que passa a ser somente leitura, e não pode mais ser votada nem fechada. Clube fora do JSON aparece como "Clube {id}", sem escudo.
3. **Temporada padrão do `/tierlist` = `TEMPORADA_TIERLIST`** (fixa no código, não depende do banco). Votação, `/tierlist_votar` e fechamento operam sempre no banco da temporada ativa; trocar `TEMPORADA_TIERLIST` com votação aberta deixa essa votação presa no banco anterior (somente leitura). `/tierlist_votar` usa a temporada gravada na votação aberta.
4. **Sincronização faz 1 requisição por hora à ESPN**, API **não oficial** (pode mudar sem aviso). Se a ESPN trocar o `partida_id` de um jogo, ele fica duplicado em `partidas` do banco da temporada (o antigo não é apagado) e só gera o aviso de mais de 380 jogos. A ESPN não traz rodada: `rodada` fica `None` e `get_rodada_atual` estima pelo nº de jogos disputados. A CDN pode devolver 403 a servidores (como a Square Cloud); os cabeçalhos de navegador e o segundo host mitigam, mas **ainda não foram testados a partir da Square Cloud**. Se o bloqueio for por IP, não resolvem: a votação funciona (clubes vêm do JSON) e a projeção fica sem jogos.
5. **Votação fechada vale a partir do fechamento:** jogos entre a abertura e o fechamento ainda usam a tierlist anterior.
6. **A tierlist oficial de 2026 é a votação de teste:** a votação 1 de `quack_bet_2026_br_tierlist.db` tem `user_id = 'teste'`, a tierlist 3-5-5-5-2 montada com a tabela final de 2026 e `fechada_em` ajustado para `2026-01-01` (decisão: 2026 fica fixada assim). Esse é o arquivo do banco local, que sobe para produção na migração; o `quack_tierlist.db` antigo da produção (só partidas, sem votação) vira `quack_tierlist.db.bak`.
7. **Backup e migração antes do deploy:** a versão com um banco por ano exige o roteiro de migração manual de [arquitetura.md](arquitetura.md#bancos-de-dados). O bot só cria o banco da temporada ativa (`quack_bet_2027_br_tierlist.db`); sem o arquivo de 2026 no lugar, `/tierlist temporada:2026` e `/2026/projecao` dizem que não há tierlist, e o bot não o recria.
8. **Voto público depende de permissão no canal:** sem "Enviar mensagens" ou "Inserir links" onde `/tierlist_votar` foi usado, o voto é gravado mas a postagem falha; só vai ao log e ao aviso privado. Não há canal alternativo, e cada revoto posta de novo (o canal pode acumular embeds da mesma pessoa).
9. **Duas sincronizações com a ESPN:** o Quack Bet cataloga pela ESPN em banco próprio (`quack_bet_2027_br.db`), identificando o jogo pelo confronto e ignorando adiados. A tierlist continua por `partida_id` e sem ignorar adiados, então os dois podem divergir.
