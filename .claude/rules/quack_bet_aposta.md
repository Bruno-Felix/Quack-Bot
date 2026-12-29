---
paths:
    - 'commands/quack_bet_aposta.py'
    - 'src/quack_bet/quack_banco.py'
    - 'src/quack_bet/resultados.py'
    - 'src/quack_tierlist/tierlist_banco.py'
    - 'src/utils/bancos.py'
    - 'src/quack_bet/endpoints_get_jogos.py'
    - 'src/quack_tierlist/endpoints_espn.py'
    - 'src/quack_bet/times.py'
    - 'src/utils/clubes_br.py'
    - 'src/data/times_br.json'
    - 'src/data/times_br_2027.json'
    - 'src/utils/rodadas_br.py'
    - 'src/data/rodadas_br_2027.json'
    - 'src/schedule.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Quack Bet (Brasileirão) — Operação e Pontuação

**Arquivo:** `commands/quack_bet_aposta.py` — Cog `QuackBetApostas`
**Lógica/dados:** `src/quack_bet/quack_banco.py`, `src/quack_bet/resultados.py` (registro do resultado), `src/quack_bet/endpoints_get_jogos.py` (usa `src/quack_tierlist/endpoints_espn.py`), `src/utils/clubes_br.py` · banco `data/quack_bet/quack_bet_2027_br.db` (`bancos.CAMINHO_QUACK_BET`); o registro do resultado também grava no da tierlist (`src/quack_tierlist/tierlist_banco.py`)
**Variável:** `QUACK_BOT_CHANNEL_ID`, o único canal usado para postar, editar, ler as reações e avisar o fechamento. Lida na importação dos módulos, sem valor padrão nem validação ao iniciar. Se estiver ausente ou não for um número, ou se o canal não existir, a postagem e o fechamento falham com erro no log e o jogo não muda de status (é tentado de novo no ciclo seguinte).

Os usuários palpitam **vitória do mandante (1)**, **empate (E)** ou **vitória do visitante (2)** reagindo à mensagem de cada jogo. Quem acerta ganha pontos por **faixa de raridade**: quanto menor a fração de palpites que acertou o jogo, mais pontos. As faixas variam por temporada (2026: 200/150/100/50; 2027 em diante: 250/200/150/100).

## Banco por temporada

O nome segue o padrão `quack_bet_{ano}_br.db` (`bancos.nome_banco`), em `data/quack_bet/`. O ano ativo é `bancos.TEMPORADA_QUACK_BET` (hoje 2027, em `src/utils/bancos.py`) e o caminho é `bancos.CAMINHO_QUACK_BET` (`quack_bet_2027_br.db`), usado pelo bot e pelo site. Cada temporada tem o seu banco: o bot cria o da temporada ativa, vazio, no start (`setup_quack_bet_database`), e os anteriores ficam intactos no disco. O `quack_bet_2026_br.db` é lido só pelo site. Com a virada, o bot não registra mais resultados nem arquiva jogos de 2026.

Até 10/12/2026 o arquivo de 2026 se chamava `quack_bet.db`, depois `quack_bet_br_2026.db`. O aviso no log (`[bancos] AVISO`) reconhece os nomes antigos. Migração em [arquitetura.md](arquitetura.md#bancos-de-dados).

## Schema (`quack_bet_{ano}_br.db`)

```sql
usuarios (
  id       TEXT PRIMARY KEY,   -- ID do usuário no Discord
  pontos   REAL DEFAULT 0,
  acertos  INTEGER DEFAULT 0
)

jogos (
  id                        INTEGER PRIMARY KEY AUTOINCREMENT, -- ID interno
  partida_id                INTEGER,  -- ID da partida na API (ESPN em 2027; Cartola em 2026)
  partida_data              TEXT,     -- 'YYYY-MM-DD HH:MM:SS' (horário de Brasília)
  status                    INTEGER DEFAULT 0,
  clube_casa                TEXT,     -- ID do clube (ESPN em 2027; Cartola em 2026)
  clube_visitante           TEXT,
  palpites_clube_casa       INTEGER DEFAULT 0,
  palpites_empate           INTEGER DEFAULT 0,
  palpites_clube_visitante  INTEGER DEFAULT 0,
  resultado                 TEXT,     -- '1' | 'E' | '2'
  message_id                TEXT,     -- mensagem do Discord com as reações
  rodada                    INTEGER   -- rodada da CBF; NULL se não houver
)

palpites (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id  TEXT,
  jogo_id  INTEGER REFERENCES jogos(id),  -- ID INTERNO do jogo
  palpite  TEXT                            -- '1' | 'E' | '2'
)
```

> Há dois identificadores de jogo: `jogos.id` (interno, usado em `palpites.jogo_id`; não muda na linha, mas um jogo apagado por adiamento e recadastrado ganha outro) e `jogos.partida_id` (da API, exibido nos rodapés `ID: …` e usado em `/registrar_resultado`; pode mudar na sincronização enquanto o jogo está em status 0 ou 1).

A coluna `rodada` é criada no start por `setup_quack_bet_database()`: no `CREATE TABLE` de banco novo, ou por `ALTER TABLE jogos ADD COLUMN rodada INTEGER` se o banco já existir sem ela (os jogos ficam sem rodada). Só o banco da temporada ativa é alterado. Se o `ALTER` falhar (ex.: banco travado), o erro sobe, o Cog `QuackBet` não carrega e `load_commands` para ali: os Cogs seguintes, a sincronização dos comandos e o agendador também não iniciam (ver [arquitetura.md](arquitetura.md#pontos-de-atenção-gerais)).

## Rodada do jogo

A ESPN não informa a rodada. Ela vem de `src/data/rodadas_br_2027.json` (tabela da CBF, `"rodada": [[mandante, visitante], …]`, IDs da ESPN), lida por `src/utils/rodadas_br.py` (usado pelo bot e pelo site). O mapa `RODADAS_POR_TEMPORADA` só tem 2027.

- A sincronização grava a rodada **ao inserir** um jogo, novo ou recadastrado por adiamento (volta com a mesma rodada). Ela **nunca muda nem preenche** a rodada de um jogo existente.
- Confronto fora do JSON ou temporada sem arquivo → `NULL`. JSON ausente ou inválido → `[rodadas] AVISO` no log (um por jogo consultado) e o jogo entra sem rodada.
- Jogos cadastrados antes da coluna são preenchidos pelo comando temporário [`/sincronizar_rodadas`](sincronizar_rodadas.md).
- A cópia `.jsonl` dos jogos apagados guarda a rodada.

**Nas mensagens** (`texto_com_rodada`), jogo sem rodada sai sem nada a mais:

| Onde | Como aparece |
|---|---|
| Mensagem de palpites | `Rodada 5 · {partida_data}` |
| Jogo adiado | `Rodada 5 · Nova data: …`, ou só `Rodada 5`, abaixo do aviso |
| Aviso de encerramento, `/arquivar_jogo` | linha `Rodada 5` acima do texto da descrição |
| Resultado publicado no canal (automático ou manual) | linha `Rodada 5` acima do texto da descrição |
| Confirmação privada do `/registrar_resultado` | linha `Rodada 5` acima do texto da descrição |
| Aviso de jogo sem resultado | `Rodada 5 · ID: … · motivo`, no campo de cada jogo |
| `/listar_jogos` | `📅 Rodada 5 · {data} \| 🆔 …` |
| `/listar_palpites` | título `Palpites do jogo {id} · Rodada 5` |
| `/proximos_jogos` | ver [quack_bet.md](quack_bet.md#proximos_jogos) |

## Status do jogo

| Valor | Significado |
|---|---|
| 0 | Cadastrado (`STATUS_CADASTRADO`) |
| 1 | Postado (`STATUS_POSTADO`) |
| 2 | Palpites encerrados |
| 3 | Finalizado (resultado registrado e pontuado) |
| 4 | Arquivado (sem resultado, encerrado de vez; `quack_banco.STATUS_ARQUIVADO`) |

Os status também decidem o encerramento do [Ranking da Tierlist](quack_tierlist.md#ranking-da-tierlist): a temporada só encerra com os jogos em 3 (`STATUS_FINALIZADO`) ou 4, com até 10 confrontos fora do banco. `quack_banco.get_status_por_confronto(temporada)` os lê em somente leitura.

```mermaid
stateDiagram-v2
    [*] --> 0: sincronização (rotina ou /catalogar_jogos)
    0 --> 1: postar_jogos (rotina das :00)
    0 --> 2: fechar_palpites (jogo postado manualmente, com message_id gravado)
    1 --> 2: fechar_palpites (lê reações quando partida_data passou)
    2 --> 3: registro do resultado (ESPN ou /registrar_resultado)
    0 --> 4: /arquivar_jogo
    1 --> 4: /arquivar_jogo
    2 --> 4: /arquivar_jogo
    1 --> [*]: adiado (linha apagada)
    2 --> [*]: adiado (linha apagada)
```

> O ciclo normal é **0 → 1 → 2 → 3**. `processar_palpites` aceita `status IN (0, 1)` para continuar fechando jogos postados manualmente (status 0 com `message_id` gravado). O status 4 é um beco sem saída: nenhuma rotina nem comando tira o jogo dele. Um jogo apagado por [adiamento](#jogos-adiados) com nova data volta como uma linha nova, com status 0.

## Origem dos dados — API da ESPN

`endpoints_get_jogos.get_lista_jogos(temporada)` (chamada bloqueante), que devolve `(jogos, adiados)`:

1. `endpoints_espn.buscar_eventos_espn(temporada)`: **uma** requisição que traz a temporada inteira (hosts, cabeçalhos e erros em [quack_tierlist.md](quack_tierlist.md#jogos-sincronização-com-a-espn)). Sem eventos → `ValueError`.
2. Eventos `STATUS_POSTPONED` (`STATUS_ADIADO`) não entram em `jogos`; só o confronto é guardado. A ESPN os devolve com `state` `post`, por isso não são montados como os outros.
3. De cada um dos demais eventos, monta `partida_id`, `partida_data` (Brasília), `clube_casa_id`, `clube_visitante_id` (IDs da ESPN, via `montar_partida`), `horario_confirmado` (`competitions[0].timeValid is True`; ausente = não confirmado), `iniciado` (`state` `in`/`post` ou `completed`) e, para o resultado, `placar_casa`, `placar_visitante`, `encerrado` (`completed` **e** `STATUS_FULL_TIME`), `finalizado_na_espn` (`completed`) e `situacao` (`status.type.name`). O placar só vem com `encerrado`; se o de algum time faltar ou não for um número inteiro, os dois ficam `None`.
4. `jogos` tem **um jogo por confronto** (mandante x visitante). Confronto repetido entre os eventos não adiados: fica a data mais recente, o jogo é marcado com `duplicado` e o log avisa (`[espn] AVISO`).
5. `adiados` são os confrontos que **só** têm evento adiado, ou seja, sem nova data.

`get_partidas_cartola` foi removida. `request_clubes_e_prox_rodada` e `extrair_jogos` continuam no arquivo, sem uso.

Nomes e emojis dos clubes vêm de `src/utils/clubes_br.py`, pelo cadastro da temporada do jogo (`titulo_confronto` / `nome_clube`). Clube sem cadastro aparece como `Clube {id}` e não interrompe o fechamento nem os embeds.

## Sincronização (`quack_banco.catalogar_novos_jogos`)

Função síncrona (chamada com `asyncio.to_thread`). Devolve `(quantidade de novos, lista dos alterados, lista dos apagados, (jogos, adiados) lidos da ESPN)`. A rotina usa o último item para registrar os resultados.

**Antes de abrir o banco:**
- jogo cujo ano de `partida_data` não é `TEMPORADA_QUACK_BET` é ignorado, com `[sincronizacao] AVISO`;
- se **qualquer** clube não estiver no cadastro da temporada (`clubes_sem_cadastro`) → `ValueError` e nada é gravado.

**Numa única transação** (`BEGIN IMMEDIATE`; `rollback` em erro), cada jogo é casado com o banco pelo **confronto** (`clube_casa`, `clube_visitante`, comparados como texto):

| Situação no banco | O que faz |
|---|---|
| Confronto não existe | `INSERT` (status 0), com a [rodada](#rodada-do-jogo) |
| Um jogo com status 0 ou 1 | Atualiza `partida_id` e `partida_data`, se mudaram (`rowcount != 1` desfaz tudo) |
| Um jogo com status 2 | Atualiza só `partida_data`, sem reabrir os palpites; o `partida_id` não muda, para continuar igual ao da mensagem de encerramento. Com confronto `duplicado`, nada muda |
| Um jogo com status 3 ou 4 | Nada |
| Jogo com status 1 ou 2 a apagar por adiamento | Ver [Jogos adiados](#jogos-adiados) |
| Mais de um jogo com o confronto | Nenhum é atualizado nem apagado; `[sincronizacao] AVISO` |

Se um `partida_id` gravado agora ficar em mais de um jogo → `ValueError` e nada é gravado (dois jogos podem trocar de ID entre si). A atualização nunca altera `status`, `message_id`, clubes, contagens nem `rodada`. Depois do `commit`, o log recebe os avisos de adiamento, os apagados e cada alteração (`[sincronizacao] jogo id=… status=… partida_id A -> B, partida_data X -> Y`). Uma falha ao escrever esse log é ignorada.

**Jogo com palpites (status 1 ou 2)** mantém a data antiga se a nova for posterior em **mais de 5 dias** de calendário (`DIAS_DE_TOLERANCIA_ADIAMENTO`). Com até 5 dias (inclusive mesmo dia e antecipação), a data é atualizada na primeira sincronização, no banco e na mensagem postada.

**Jogo já postado (status 1)** também mantém a data antiga, com aviso no log, quando:
- a ESPN diz que a partida começou ou terminou e a data nova é **posterior** à atual;
- o horário novo não está confirmado e a data nova já passou.

Nesses casos o `partida_id` novo ainda é gravado.

**Horários confirmados:** `quack_banco.confrontos_confirmados` guarda em memória os confrontos com `horario_confirmado` da última sincronização completa. Se a ESPN falhar, vale a última consulta boa. Ao reiniciar, o conjunto começa vazio. Além da postagem, ele decide quando `/proximos_jogos` e a página do jogo no site mostram "horário a definir", por meio de `quack_banco.horario_confirmado` (ver [quack_bet.md](quack_bet.md#horário-confirmado)).

## Jogos adiados

Vale só para jogos com status 1 ou 2, e só quando há um jogo do confronto no banco. A contagem de dias parte da data gravada: duas mudanças de até 5 dias mantêm os palpites, mesmo somando mais.

| O que a ESPN mostra | O que acontece |
|---|---|
| Nova data até 5 dias depois, ou antes | Jogo e palpites ficam; a data é atualizada |
| Mais de 5 dias, horário confirmado | Jogo e palpites são apagados e o jogo é recadastrado |
| Só evento adiado (sem nova data) | Jogo e palpites são apagados, sem recadastro |
| Mais de 5 dias, horário não confirmado | Mantém a data antiga (o jogo fecha nela); só é apagado depois da confirmação |
| Mais de 5 dias, nova data passada ou a menos de 1 hora | Não apaga; `[adiamento] AVISO` (um quack mod precisa decidir) |

**Quando apaga** (nada é apagado na primeira vez):
- o adiamento precisa aparecer em duas sincronizações seguidas, com pelo menos **20 minutos** entre elas (`INTERVALO_ENTRE_DETECCOES`). `/catalogar_jogos` também conta;
- uma sincronização boa sem o adiamento, ou com o jogo ausente da resposta, zera a contagem. Passar de "sem data" para "nova data" (ou o contrário) também zera. Consulta que falha não conta nem zera;
- confronto `duplicado` ou repetido no banco nunca é apagado;
- mais de **10** exclusões na mesma sincronização (`LIMITE_DE_EXCLUSOES`): nenhuma é feita, e o resto da sincronização é gravado.

**Como apaga** (`_apagar_jogo`, na mesma transação da sincronização):
1. Grava a cópia (linha completa de `jogos` e todos os `(user_id, palpite)`) e só segue com ela no disco (`fsync`). Se falhar, nada é gravado.
2. `DELETE` dos palpites e do jogo (`status IN (1, 2)`; `rowcount != 1` desfaz tudo).
3. Com nova data, `INSERT` de um jogo novo: status 0, sem mensagem, contagens zeradas, com o `partida_id` atual da ESPN.

`usuarios` não é alterada (jogo apagado não tinha pontuado). O log registra `[adiamento] APAGADO` com confronto, datas, status e total de palpites.

**No Discord:**
- a mensagem original passa a dizer "Jogo adiado: os palpites não valem", com a nova data, se houver, e sem o rodapé de ID (`editar_mensagens_adiadas`);
- o jogo recadastrado segue a postagem normal (até 5 dias antes, com horário confirmado), com a linha "Jogo remarcado: palpite de novo, os palpites anteriores não valem". Isso vale também para o jogo que volta depois de apagado sem data.

**Cópia** (`bancos.CAMINHO_PALPITES_APAGADOS`): `data/quack_bet/quack_bet_2027_br_palpites_apagados.jsonl`, um JSON por linha (`apagado_em`, `jogo`, `palpites`), com IDs do Discord, ignorado pelo git. Se a transação for desfeita depois da gravação, sobra um registro de um jogo que não foi apagado. Jogo com status 1 não tem palpites no banco (são só reações na mensagem), então a cópia dele sai sem palpites. Não há comando para restaurar.

---

## Comandos

### `/catalogar_jogos`

Roda a sincronização na hora.

**Resposta:** pública. Sem checagem de permissão.

1. Sob a trava `trava_jogos` (a mesma da rotina), `catalogar_novos_jogos()`. Se falhar → `❌ Erro ao catalogar os jogos: {erro}` (e `[catalogar_jogos] ERRO` no log).
2. Edita as mensagens dos jogos apagados (`editar_mensagens_adiadas`) e as dos que mudaram de data (`editar_embeds_pendentes`).
3. Embed `Quack Bet • Jogos Catalogados` com `"{n} novos jogos"`. Não informa os alterados nem os apagados (só o log), e os recadastrados não entram em `n`.

Conta como detecção de adiamento, então **pode apagar jogo e palpites** (ver [Jogos adiados](#jogos-adiados)).

Não posta, não fecha palpites e não registra resultados.

### `/registrar_resultado partida_id gols_casa gols_visitante`

Registra na mão o placar de um jogo. Finaliza, pontua e grava na projeção (ver [Registro do resultado](#registro-do-resultado)).

| Parâmetro | Tipo | Regra |
|---|---|---|
| `partida_id` | int | ID da partida (rodapé das mensagens) |
| `gols_casa` | int | gols do mandante, 0 ou mais (sem máximo) |
| `gols_visitante` | int | gols do visitante, 0 ou mais |

**Permissão:** só o cargo `quack mod` (`app_commands.checks.has_role`). Sem o cargo, ou fora de um servidor: `❌ Só quack mods podem registrar resultados.` Todas as respostas ao mod são **efêmeras**; o resultado é publicado no canal do Quack Bot.

1. `resultados.validar_manual` (só leitura) recusa com `❌ Erro: {motivo}` quando: os gols são negativos; o jogo não existe; há mais de um jogo com o ID ou com o confronto; o status não é 2 (0 não postado, 1 palpites abertos, 3 já tem resultado, 4 arquivado); ou não passaram **1h45** da `partida_data` (a resposta diz a partir de que horas pode).
2. Mostra uma prévia só para o mod (confronto, rodada se houver, placar, resultado `1/E/2`, ID e o aviso de que não há como corrigir), com **Confirmar** e **Cancelar**. Só quem usou o comando pode clicar. Sem resposta em **2 minutos**, a mensagem passa a "Confirmação expirada. Nada foi gravado.".
3. Ao confirmar, responde "Registrando...", pega a trava `trava_jogos`, valida tudo de novo (recusa também se o ID interno do jogo mudou, ou se a ESPN registrou antes) e grava. Erro → `❌ Erro: {motivo}. Nada foi gravado.`
4. Publica o embed no canal, com "registrado na mão". Se o envio falhar, o mod é avisado e o bot tenta de novo no próximo ciclo.

### Registro do resultado

`src/quack_bet/resultados.py`. O placar é a única informação de resultado, venha da ESPN (rotina) ou de um quack mod. O resultado (`1`, `E` ou `2`) é calculado dele (`calcular_resultado`). O **primeiro registro é definitivo**: não há comando para corrigir, e a ESPN não altera o placar depois.

`registrar(jogo_id, gols_casa, gols_visitante, origem, autor)` grava nos dois bancos ou em nenhum:

1. Recusa se `TEMPORADA_QUACK_BET` e `TEMPORADA_TIERLIST` forem diferentes.
2. Abre o banco dos palpites e anexa (`ATTACH`) o da tierlist, os dois em `mode=rw`: **nenhum arquivo é criado**, então o banco da tierlist precisa existir.
3. Recusa se um dos dois estiver em journal `wal`, `memory` ou `off` (o SQLite não garante o commit conjunto). O esperado é `delete`.
4. Numa transação `BEGIN IMMEDIATE`: relê o jogo pelo ID interno, exige status 2 e jogo único (ID e confronto); muda para status 3 com o resultado; pontua os acertadores; grava o placar na projeção (`tierlist_banco.gravar_placar_do_registro`). Cada `UPDATE` (jogo, cada usuário, projeção) precisa alterar uma linha.
5. Um único `commit`. Qualquer erro desfaz tudo, e o jogo continua em status 2.
6. Log: `[resultado] jogo id=… partida_id=… placar=… origem=ESPN|manual por=… pontos=… acertadores=[…]`.

**Linha gravada na projeção** (pelo confronto, na tabela `partidas`): a que já tem placar (o placar é substituído), senão a de mesmo `partida_id`, senão a de data mais recente. Sem nenhuma, insere uma (`rodada` nula); se o `partida_id` já estiver em outro confronto, usa um ID negativo. Com **duas** linhas do confronto já com placar, o registro é recusado.

**Mensagem pública** (`montar_embed_resultado`): confronto, rodada (se houver), "Jogo com resultado registrado" (mais "na mão" no manual), placar, resultado `1/E/2`, `"{acertadores} usuários ganharam **{pontos} pontos**"` (pontos **por acertador**) e rodapé `ID: {partida_id}`.

#### Pontuação

`pontuar_usuarios(cursor, id, resultado)` roda dentro da transação do registro (sem conexão nem commit próprios) e usa `calcular_pontos_por_acerto(acertadores, total, temporada)`, com a temporada tirada do ano de `partida_data` (`temporada_do_jogo`):

```
total       = palpites_clube_casa + palpites_empate + palpites_clube_visitante
acertadores = contador do resultado correto
fração      = acertadores / total
```

| Fração de acertadores | 2026 | 2027 em diante |
|---|---|---|
| até 25% | **200** | **250** |
| até 50% | **150** | **200** |
| até 75% | **100** | **150** |
| acima de 75% | **50** | **100** |

- As faixas ficam em `quack_banco.FAIXAS_POR_TEMPORADA`. Ano sem entrada usa a regra mais recente anterior a ele (2028 usa a de 2027); ano anterior à primeira entrada usa a primeira. Data inválida → ano atual.
- O limite entra na faixa mais rara: 3 acertos em 12 palpites (25%) ficam na primeira faixa.
- Se ninguém acertou (`acertadores == 0`) → nada é distribuído (`pontos_distribuidos = 0`, `acertadores = 0`).
- Cada `palpites.user_id` com `jogo_id = id` e `palpite = resultado` recebe `pontos += pontos` e `acertos += 1`. Se um deles não existir em `usuarios`, o registro inteiro é desfeito.
- Exemplos:

| Casa | Empate | Visitante | Resultado | Fração | 2026 | 2027 |
|---|---|---|---|---|---|---|
| 8 | 1 | 1 | 1 | 80% | **50** | **100** |
| 8 | 1 | 1 | E | 10% | **200** | **250** |
| 6 | 3 | 3 | 2 | 25% | **200** | **250** |
| 4 | 4 | 4 | 1 | 33% | **150** | **200** |
| 5 | 5 | 0 | 2 | — | **0** | **0** (ninguém acertou) |

**Histórico:** até 10/12/2026 a regra era `round(total / acertadores, 2)` (proporcional, sem teto). A troca aconteceu porque essa fórmula premiava escolher sempre a opção menos votada: numa simulação com a temporada 2026, essa estratégia fixa terminaria em 1º. Em 10/12/2026 a temporada 2026 inteira foi recalculada em produção com 200/150/100/50 (com um comando `/recalcular_pontos` temporário, já removido; a lógica está no histórico do git) e ficou decidido usar 250/200/150/100 a partir de 2027 (zebra vale no máximo 2,5 vezes um acerto óbvio). Análise e decisões em [docs/planejamento_brasileirao_2027.md](../../docs/planejamento_brasileirao_2027.md).

### `/arquivar_jogo partida_id`

Encerra de vez um jogo que não terá resultado (ex.: cancelado, ou adiado que o bot não apagou).

| Parâmetro | Tipo | Regra |
|---|---|---|
| `partida_id` | int | ID da partida (rodapé das mensagens) |

**Permissão:** só o cargo `quack mod` (`QUACK_MOD_ROLE_ID = 1445483604992987267`, checado com `app_commands.checks.has_role`). Quem não tem o cargo, ou usa o comando fora de um servidor, recebe `❌ Só quack mods podem arquivar jogos.` **efêmero**. Os demais erros voltam públicos.

1. Sob a trava `trava_jogos` (espera a rotina terminar), `quack_banco.arquivar_jogo(partida_id)`:
   - Busca o jogo por `partida_id`. Não existe → `ValueError` ("Jogo com id … não encontrado.").
   - Status 3 → `ValueError` ("já finalizado, não pode ser arquivado"). Status 4 → `ValueError` ("já arquivado").
   - Conta os palpites do jogo (`palpites.jogo_id`).
   - `UPDATE jogos SET status = 4 WHERE id = ? AND status IN (0, 1, 2)`. Se `rowcount != 1` (status mudou no meio) → `rollback` e `ValueError`.
   - Não mexe em `palpites`, `resultado`, `message_id` nem `usuarios`.
   - Imprime no log do bot uma linha `[arquivar_jogo] …` com `id` interno, `partida_id`, data, clubes e **status anterior**.
2. Erros `ValueError` voltam como `❌ Erro: {mensagem}`.
3. Embed: confronto, descrição "Jogo arquivado sem resultado", campos "Status anterior" e "Palpites" ("Palpites mantidos: N, ninguém pontuou") e rodapé `ID: {partida_id}`.

Efeitos: o jogo deixa de ser pego por `processar_palpites` (`status IN (0, 1)`), por `get_jogos_postagem` (`status = 0`) e pelo registro de resultado (exige 2), a projeção volta a receber o placar da ESPN para o confronto, e a sincronização não altera sua data nem seu ID, nem o apaga por adiamento. Palpites já gravados ficam no banco, sem pontuar. **Não existe comando para desarquivar**: o `print` do passo 1 é o único rastro do status anterior.

### `/listar_jogos status`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `status` | int | 0, 1, 2, 3 ou 4 |

**Resposta:** pública.

1. Status inválido → `❌ Status inválido. Use apenas: 0, 1, 2, 3 ou 4.`
2. `get_jogos_por_status(status)` → `SELECT … WHERE status = ? ORDER BY partida_data ASC`.
3. Vazio → `📭 Nenhum jogo encontrado com esse status.`
4. Embed `Quack Bet • Jogos {Cadastrados|Postados|Palpites encerrados|Finalizados|Arquivados}` com **até 20** jogos: confronto e `📅 {data} | 🆔 {partida_id} {message_id}` (com a rodada antes da data, se houver). A `{data}` é a do banco, sem passar por `horario_confirmado`.

Útil para descobrir o `partida_id` antes de um `/registrar_resultado` manual (status 2) ou `/arquivar_jogo`, para conferir se o `message_id` foi gravado e para conferir os arquivados.

### `/listar_usuarios`

**Resposta:** pública.

1. `get_usuarios()` → `SELECT id, pontos, acertos FROM usuarios ORDER BY pontos DESC, acertos DESC`.
2. Vazio → `📭 Nenhum usuário encontrado.`
3. Embed `Quack Bet • Usuários` com **até 20** usuários: `"{n}. Usuário ID: {id}"` / `⭐ Pontos | 🎯 Acertos` (pontos sem casas decimais). Mostra o ID cru, sem nome.

### `/listar_palpites jogo_id`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `jogo_id` | int | ID **interno** (`jogos.id`), não o `partida_id` |

**Resposta:** efêmera.

1. `listar_palpites_jogo(jogo_id)` → `SELECT user_id, palpite FROM palpites WHERE jogo_id = ?`.
2. Vazio → "Nenhum palpite encontrado para este jogo."
3. Texto: `📊 **Palpites do jogo {id}:**` (com ` · Rodada N` no título, lida por `get_jogo`, se houver) + uma linha `• <@user> → \`palpite\`` por palpite.

### `/atualizar_usuario` (desativado)

Está comentado no Cog. A função de banco `atualizar_usuario(user_id, pontos, acertos)` continua existindo: sobrescreve os totais de um usuário existente.

---

## Rotinas automáticas

### `rotina_quack_bet(postar=True)`

Agendada a cada hora: `:00` com postagem e `:30` com `postar=False`. Roda inteira sob `self.trava_jogos` (`asyncio.Lock`), nesta ordem:

1. **Sincronizar** (`_sincronizar_jogos`, em `asyncio.to_thread`). Jogos com status 1 ou 2 e `message_id` que mudaram entram em `self.embeds_pendentes`. Os apagados saem dessa lista, entram em `self.adiados_pendentes` (se tiverem `message_id`) e o confronto vai para `self.confrontos_remarcados`.
2. **Editar mensagens** dos apagados (`editar_mensagens_adiadas`).
3. **Editar mensagens** com data nova (`editar_embeds_pendentes`).
4. **Fechar palpites** (`fechar_palpites`).
5. **Registrar resultados** (`registrar_resultados`, ver [abaixo](#resultado-automático)), só com a consulta deste ciclo.
6. **Publicar resultados** gravados (`enviar_resultados_pendentes`).
7. **Avisar** os jogos sem resultado (`enviar_avisos`).
8. **Postar** (`postar_jogos`), só às `:00`.

Cada etapa trata o próprio erro (`[rotina_quack_bet] ERRO em …`), então a ESPN fora do ar não impede fechar nem postar o que já está no banco.

A mesma trava é usada pelo `/catalogar_jogos`, pela gravação do registro manual, pelo `/arquivar_jogo` e pelo temporário [`/sincronizar_rodadas`](sincronizar_rodadas.md).

### Resultado automático

`resultados.processar_resultados(leitura, falha)`, para cada jogo com status 2:

- **Registra** quando a ESPN mostra o mesmo placar, com o jogo em `STATUS_FULL_TIME`, em duas consultas da rotina com **20 minutos ou mais** entre elas (`INTERVALO_ENTRE_CONSULTAS`). Na prática, no ciclo seguinte.
- Placar diferente recomeça a contagem. Jogo ausente, adiado, duplicado, sem placar válido ou não encerrado zera. Consulta que falha não conta nem zera.
- Jogo que a ESPN adiou para mais de 5 dias depois (`passa_da_tolerancia`) e que não foi apagado não é registrado: um mod registra na mão ou arquiva.

**Aviso no canal:** passadas **2h30** da `partida_data` (`PRAZO_PARA_AVISO`) sem resultado, embed `Quack Bet • Jogos sem resultado` com a rodada (se houver), o ID e o motivo de cada jogo (até 10 por mensagem; motivo cortado em 300 caracteres):

| Situação | Motivo no aviso |
|---|---|
| Sincronização falhou | a consulta à ESPN falhou, com o erro |
| Jogo ausente, ou adiado sem data | não veio na resposta / adiado sem nova data |
| Confronto duplicado na ESPN | mais de um evento |
| Adiado acima de 5 dias | nova data; registrar na mão ou arquivar |
| Não encerrado, ou encerrado de outro modo | situação informada pela ESPN |
| Encerrado sem placar válido | sem um placar válido |
| Placar mudou entre as consultas | placar anterior e novo |
| Erro ao gravar | o texto do erro |

Não há aviso enquanto o primeiro placar visto aguarda a segunda consulta. É **um aviso por jogo** (e por dia do jogo), marcado só depois de enviado; o bot continua tentando registrar.

Contagem das consultas, avisos dados e mensagens de resultado não enviadas ficam **só em memória**.

### `editar_embeds_pendentes()` e `editar_mensagens_adiadas()`

As duas buscam a mensagem no canal `QUACK_BOT_CHANNEL_ID` e substituem o embed (`_editar_mensagem`):
- **data nova:** relê o jogo (`get_jogo`) e monta `montar_embed_jogo` (confronto, data e rodapé `ID: …` atuais). Jogo que não existe mais no banco sai da lista com `[embed] AVISO`;
- **adiado:** monta `montar_embed_adiado` com os dados guardados na exclusão.

Mensagem inexistente ou sem permissão → desiste e avisa (`[embed] AVISO`). Outro erro → tenta no próximo ciclo (`[embed] ERRO`), sem interromper as demais. O banco não é desfeito. As listas ficam só em memória.

### `postar_jogos()`

1. `get_jogos_postagem()` (não grava nada):
   - Seleciona jogos `status = 0`, `message_id IS NULL` e `partida_data` entre agora (Brasília) e agora + **5 dias** (`DIAS_ANTECEDENCIA_POSTAGEM`), ordenados por data.
   - Descarta os confrontos sem horário confirmado, com `[postagem] AVISO` no log.
2. No canal `QUACK_BOT_CHANNEL_ID`, para cada jogo:
   - Embed: confronto, rodada (se houver) e data, rodapé `ID: {partida_id}`, mais a linha de jogo remarcado se o confronto estiver em `confrontos_remarcados`.
   - Reações `1️⃣`, `🇪`, `2️⃣`.
   - `atualizar_message_id(partida_id, message.id)` grava o `message_id` e muda para **status 1**, só se o jogo ainda estiver com status 0 (filtrando por `partida_id`). Se não estiver, a mensagem enviada é apagada, com `[postagem] AVISO`.
   - Erro num jogo vai para o log (`[postagem] ERRO`) e não impede os seguintes. Se o envio falhar, é tentado de novo na hora seguinte.

### `fechar_palpites()`

1. `processar_palpites(bot)`:
   1. Pega o canal `QUACK_BOT_CHANNEL_ID`.
   2. Seleciona jogos `status IN (0, 1)` e `partida_data <= agora` (Brasília).
   3. Para cada jogo (`_fechar_jogo`; erro num jogo vai para o log e os seguintes continuam):
      - `fetch_message(message_id)`. Falha (mensagem apagada, `message_id` nulo…) → loga e **pula** o jogo, que continua no mesmo status e é tentado de novo no próximo ciclo.
      - Para cada reação mapeada (`1️⃣→1`, `🇪→E`, `2️⃣→2`), itera os usuários, ignora bots, cria o usuário em `usuarios` se não existir, insere uma linha em `palpites` e incrementa o contador.
      - Reações com outros emojis são ignoradas.
      - `UPDATE jogos SET palpites_* = contagens, status = 2 WHERE id = ? AND status IN (0, 1)`. Se o jogo saiu desses status durante a leitura, faz `rollback` (nenhum palpite nem usuário é gravado), loga `[fechamento] AVISO` e não envia a mensagem de encerramento. Erro no meio também descarta os palpites parciais do jogo.
2. Para cada jogo processado, envia no canal `QUACK_BOT_CHANNEL_ID` um embed "Os palpites desse jogo foram encerrados!" com a contagem de cada opção e rodapé `ID: {partida_id}`. Falha no envio vai para o log (`[fechamento] ERRO`).

O palpite vale até o **horário de início** do jogo (a `partida_data` do banco), com resolução de até 30 min (o fechamento só roda em `:00` e `:30`). Reações feitas entre o início do jogo e o próximo ciclo ainda contam.

### `ler_palpites_mensagem(bot, message_id)` — leitura sem gravar

Usada pelo site ([site.md](site.md)) para mostrar os palpites de jogos ainda abertos. Busca a mensagem no canal `QUACK_BOT_CHANNEL_ID`, lê as reações `1️⃣/🇪/2️⃣` (ignora bots e outros emojis) e devolve `[(user_id, palpite)]`. Não grava no banco nem muda status; lança exceção se o canal ou a mensagem não puderem ser lidos (canal ausente: `RuntimeError` "Canal do Quack Bot não encontrado.").

### `corrigir_message_ids()` — utilitário manual

Função de uso único em `quack_banco.py`, com um dicionário fixo `partida_id → message_id` de 2026. Não é chamada por nenhum comando. Se rodada à mão, grava no banco da temporada **ativa**.

---

## Pontos de atenção

1. **Reinício com a ESPN fora do ar:** os horários confirmados ficam só em memória, então nada é postado até uma sincronização dar certo, e os jogos com status 0 aparecem como "horário a definir" em `/proximos_jogos` e na página do jogo. No reinício também se perdem as mensagens pendentes de edição, a contagem das detecções de adiamento, os avisos já dados (podem se repetir), a linha de jogo remarcado, a contagem das consultas do placar e as mensagens de resultado não enviadas.
2. **Jogo adiado pode fechar na data antiga antes de ser apagado:** se ela chegar antes da segunda detecção, ou antes de o novo horário ser confirmado, o jogo vai para status 2 e é apagado depois. Se um mod registrar o resultado antes, vai para status 3 e não é mais corrigido.
3. **Jogos sem `message_id` com data passada** não são postados e continuam em status 0. `fechar_palpites` tenta buscá-los a cada ciclo e loga erro. Acontece, por exemplo, com o bot parado ou com horário nunca confirmado.
4. **Um clube sem cadastro aborta a sincronização inteira** (nada é gravado) até o JSON da temporada ser corrigido.
5. **Reação que falha reposta o jogo:** o `message_id` só é gravado depois das três reações. Se a mensagem sair e uma reação falhar, o jogo é postado de novo na hora seguinte, e os palpites da primeira mensagem não contam. Risco aceito em 25/12/2026: é raro, nunca aconteceu, e o discord.py já repete as falhas comuns.
6. **`/arquivar_jogo` pode arquivar o jogo recém-recadastrado:** ele espera a trava e só então busca pelo `partida_id`. Se a rotina apagar e recadastrar o jogo com o mesmo ID nesse meio, o arquivado é o novo.
7. **Transação longa no fechamento:** `_fechar_jogo` abre a transação no primeiro palpite e a mantém enquanto lê as demais reações no Discord. O registro, o arquivamento e o `/sincronizar_rodadas` esperam a trava, então não disputam o banco com ela.
8. **Mais de uma reação por usuário:** quem reage em `1️⃣` e `2️⃣` gera duas linhas em `palpites`, conta duas vezes no total e pode pontuar com qualquer um dos resultados.
9. **Resultado errado não tem correção pelo bot:** duas consultas iguais e erradas da ESPN, ou um placar errado confirmado por um mod, viram resultado definitivo.
10. **Sem permissão:** qualquer membro pode catalogar e listar jogos, usuários e palpites. Só `/registrar_resultado`, `/arquivar_jogo` e o temporário [`/sincronizar_rodadas`](sincronizar_rodadas.md) conferem o cargo (`quack mod`).
11. **Só jogos com status 2 geram aviso:** um jogo que não fecha (mensagem apagada ou ilegível) fica em status 1, sem resultado, sem aviso e sem placar na projeção; só o log mostra, até alguém arquivar.
12. **Banco por temporada depende da constante:** `usuarios.pontos`/`acertos` são acumulados e `jogos` não tem coluna de temporada. A próxima virada exige trocar `TEMPORADA_QUACK_BET` e cadastrar os clubes do ano em `clubes_br.py` e, para os jogos terem rodada, o JSON do ano em `RODADAS_POR_TEMPORADA` (`src/utils/rodadas_br.py`). A sincronização só grava jogos do ano da constante.
13. **Arquivar é irreversível pelo bot:** não há `/desarquivar_jogo`. Reverter exige editar o banco à mão, e o status anterior só está na linha `[arquivar_jogo]` do log. Fazer backup do `.db` antes de arquivar em produção.
14. **`/proximos_jogos` lista jogos arquivados com data futura:** o status 4 não entra em `fechar_palpites`, mas `/proximos_jogos` não filtra status.
15. **`/listar_jogos` mostra horário provisório como certo:** em status 0, a data do banco aparece sem indicar se a ESPN já confirmou o horário.
16. **A exclusão por adiamento é automática**, sem confirmação de um mod. Se a ESPN errar em duas sincronizações seguidas, os palpites são apagados; recuperar é manual, pela cópia `.jsonl` (em jogo com status 1, só pelas reações na mensagem antiga).
17. **Data nova em jogo com palpites encerrados:** a mensagem original passa a mostrar a nova data sem dizer que os palpites fecharam, e novas reações não contam. A data é aplicada mesmo com horário não confirmado.
18. **Só a mensagem original é editada** num jogo apagado: o aviso "Os palpites desse jogo foram encerrados!", se já foi enviado, continua no canal.
19. **Acima de 10 adiamentos**, nada é apagado enquanto o total não baixar; o log avisa a cada sincronização.
20. **Erro do banco vai inteiro para o canal:** se o registro automático falhar, o aviso mostra o texto do SQLite, que pode incluir o caminho do arquivo no servidor. A resposta ao mod tem o mesmo texto.
21. **Aviso de adiado sem data pode sair pouco antes da exclusão:** ele diz que o bot continua tentando, mas na segunda detecção o jogo e os palpites são apagados.
22. **Jogo com paralisação ou acréscimos longos** pode gerar o aviso das 2h30 mesmo sem problema.
