---
paths:
    - 'commands/quack_bet_aposta.py'
    - 'src/quack_bet/quack_banco.py'
    - 'src/utils/bancos.py'
    - 'src/quack_bet/endpoints_get_jogos.py'
    - 'src/quack_bet/times.py'
    - 'src/data/times_br.json'
    - 'src/schedule.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Quack Bet (Brasileirão) — Operação e Pontuação

**Arquivo:** `commands/quack_bet_aposta.py` — Cog `QuackBetApostas`
**Lógica/dados:** `src/quack_bet/quack_banco.py`, `src/quack_bet/endpoints_get_jogos.py` · banco `data/quack_bet/quack_bet_2026_br.db` (`bancos.CAMINHO_QUACK_BET`)
**Variável:** `ESPORTES_CHANNEL_ID`

Os usuários palpitam **vitória do mandante (1)**, **empate (E)** ou **vitória do visitante (2)** reagindo à mensagem de cada jogo. Quem acerta ganha pontos por **faixa de raridade**: quanto menor a fração de palpites que acertou o jogo, mais pontos. As faixas variam por temporada (2026: 200/150/100/50; 2027 em diante: 250/200/150/100).

## Banco por temporada

O nome segue o padrão `quack_bet_{ano}_br.db` (`bancos.nome_banco`), em `data/quack_bet/`. O ano ativo é `bancos.TEMPORADA_QUACK_BET` (hoje 2026, em `src/utils/bancos.py`) e o caminho é `bancos.CAMINHO_QUACK_BET` (`quack_bet_2026_br.db`), usado pelo bot e pelo site. Cada temporada tem o seu banco: na virada, trocar `TEMPORADA_QUACK_BET` para 2027; o bot cria `quack_bet_2027_br.db` vazio no próximo start e o de 2026 fica intacto no disco (o site lê os dois).

Até 10/12/2026 o arquivo se chamava `quack_bet.db`, depois `quack_bet_br_2026.db`. Hoje o nome é `quack_bet_2026_br.db`; o aviso no log (`[bancos] AVISO`) reconhece os nomes antigos. Migração em [arquitetura.md](arquitetura.md#bancos-de-dados).

## Schema (`quack_bet_2026_br.db`)

```sql
usuarios (
  id       TEXT PRIMARY KEY,   -- ID do usuário no Discord
  pontos   REAL DEFAULT 0,
  acertos  INTEGER DEFAULT 0
)

jogos (
  id                        INTEGER PRIMARY KEY AUTOINCREMENT, -- ID interno
  partida_id                INTEGER,  -- ID da partida na API do Cartola
  partida_data              TEXT,     -- 'YYYY-MM-DD HH:MM:SS' (horário de Brasília, vindo da API)
  status                    INTEGER DEFAULT 0,
  clube_casa                TEXT,     -- ID do clube (Cartola)
  clube_visitante           TEXT,
  palpites_clube_casa       INTEGER DEFAULT 0,
  palpites_empate           INTEGER DEFAULT 0,
  palpites_clube_visitante  INTEGER DEFAULT 0,
  resultado                 TEXT,     -- '1' | 'E' | '2'
  message_id                TEXT      -- mensagem do Discord com as reações
)

palpites (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id  TEXT,
  jogo_id  INTEGER REFERENCES jogos(id),  -- ID INTERNO do jogo
  palpite  TEXT                            -- '1' | 'E' | '2'
)
```

> Há dois identificadores de jogo: `jogos.id` (interno, usado em `palpites.jogo_id`) e `jogos.partida_id` (Cartola, exibido nos rodapés `ID: …` e usado em `/registrar_resultado`).

## Status do jogo

| Valor | Significado |
|---|---|
| 0 | Cadastrado |
| 1 | Postado |
| 2 | Palpites encerrados |
| 3 | Finalizado (resultado registrado e pontuado) |
| 4 | Arquivado (sem resultado, encerrado de vez; `quack_banco.STATUS_ARQUIVADO`) |

```mermaid
stateDiagram-v2
    [*] --> 0: /catalogar_jogos
    0 --> 1: postar_jogos (automático, a cada hora :00)
    0 --> 2: fechar_palpites (jogo postado manualmente, com message_id gravado)
    1 --> 2: fechar_palpites (lê reações quando partida_data passou)
    2 --> 3: /registrar_resultado
    0 --> 4: /arquivar_jogo
    1 --> 4: /arquivar_jogo
    2 --> 4: /arquivar_jogo
```

> O ciclo normal é **0 → 1 → 2 → 3**. `processar_palpites` aceita `status IN (0, 1)` para continuar fechando jogos postados manualmente (status 0 com `message_id` gravado). O status 4 é um beco sem saída: nenhuma rotina nem comando tira o jogo dele.

## Origem dos dados — API do Cartola

`endpoints_get_jogos.get_lista_jogos()`:

1. `GET https://api.cartola.globo.com/partidas` (timeout 10 s, `raise_for_status`).
2. Lê `partidas[]` da rodada atual e devolve, para cada uma:
   `partida_id`, `partida_data`, `clube_casa_id`, `clube_visitante_id`.

Funções não usadas no mesmo arquivo: `request_clubes_e_prox_rodada`, `extrair_jogos`.

Clubes são resolvidos por ID em `src/data/times_br.json` (`get_clubes_br_por_id`). Um clube que não está no JSON resulta em `None` e quebra a montagem do embed.

---

## Comandos

### `/catalogar_jogos`

Importa os jogos da rodada atual da API do Cartola.

**Resposta:** pública. Sem checagem de permissão.

1. `quack_banco.catalogar_novos_jogos()`:
   - Busca a lista da API.
   - Para cada partida, se já existe `jogos.partida_id` igual → ignora (deduplicação).
   - Senão `INSERT` com `partida_id`, `partida_data`, `clube_casa`, `clube_visitante` (status padrão 0).
   - Retorna a quantidade inserida.
2. Embed `Quack Bet • Jogos Catalogados` com `"{n} novos jogos"`.

Erro na API (timeout, HTTP ≠ 2xx) não é tratado: a interação fica sem resposta.

### `/registrar_resultado partida_id resultado`

Fecha o jogo e distribui os pontos.

| Parâmetro | Tipo | Regra |
|---|---|---|
| `partida_id` | int | ID **do Cartola** (rodapé das mensagens) |
| `resultado` | str | exatamente `1`, `E` ou `2` (maiúsculo) |

**Resposta:** pública. Sem checagem de permissão.

1. Resultado fora de `1/E/2` → `❌ Resultado inválido. Use apenas: 1, E ou 2.`
2. `quack_banco.registrar_resultado(partida_id, resultado)`:
   - Busca o jogo por `partida_id`. Não existe → `ValueError` ("Jogo com id … não encontrado.").
   - Exige `status == 2`. Caso contrário → `ValueError` ("… não pode ser atualizado. Status atual: X"). Isso impede registrar duas vezes ou antes de fechar os palpites.
   - `UPDATE jogos SET status = 3, resultado = ?`.
   - Chama `pontuar_usuarios(jogo.id, resultado)`.
3. Erros `ValueError` voltam como `❌ Erro: {mensagem}`.
4. Embed (cor `0x1abc9c`): confronto, resultado, `"{acertadores} usuários ganharam **{pontos} pontos**"` (pontos **por acertador**, sem casas decimais) e rodapé `ID: {partida_id}`, igual ao da postagem e do fechamento, para rastrear as mensagens do mesmo jogo.

#### Pontuação

`pontuar_usuarios(id, resultado)` usa `calcular_pontos_por_acerto(acertadores, total, temporada)`, com a temporada tirada do ano de `partida_data` (`temporada_do_jogo`):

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
- Cada `palpites.user_id` com `jogo_id = id` e `palpite = resultado` recebe `pontos += pontos` e `acertos += 1`.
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

Encerra de vez um jogo que não terá resultado (ex.: adiado e nunca remarcado).

| Parâmetro | Tipo | Regra |
|---|---|---|
| `partida_id` | int | ID **do Cartola** (rodapé das mensagens) |

**Permissão:** só o cargo `quack mod` (`QUACK_MOD_ROLE_ID = 1445483604992987267`, checado com `app_commands.checks.has_role`). Quem não tem o cargo, ou usa o comando fora de um servidor, recebe `❌ Só quack mods podem arquivar jogos.` **efêmero**. Os demais erros voltam públicos.

1. `quack_banco.arquivar_jogo(partida_id)`:
   - Busca o jogo por `partida_id`. Não existe → `ValueError` ("Jogo com id … não encontrado.").
   - Status 3 → `ValueError` ("já finalizado, não pode ser arquivado"). Status 4 → `ValueError` ("já arquivado").
   - Conta os palpites do jogo (`palpites.jogo_id`).
   - `UPDATE jogos SET status = 4 WHERE id = ? AND status IN (0, 1, 2)`. Se `rowcount != 1` (status mudou no meio) → `rollback` e `ValueError`.
   - Não mexe em `palpites`, `resultado`, `message_id` nem `usuarios`.
   - Imprime no log do bot uma linha `[arquivar_jogo] …` com `id` interno, `partida_id`, data, clubes e **status anterior**.
2. Erros `ValueError` voltam como `❌ Erro: {mensagem}`.
3. Embed: confronto, descrição "Jogo arquivado sem resultado", campos "Status anterior" e "Palpites" ("Palpites mantidos: N, ninguém pontuou") e rodapé `ID: {partida_id}`.

Efeitos: o jogo deixa de ser pego por `processar_palpites` (`status IN (0, 1)`), por `get_jogos_postagem` (`status = 0`) e por `registrar_resultado` (exige 2). Palpites já gravados ficam no banco, sem pontuar. **Não existe comando para desarquivar**: o `print` do passo 1 é o único rastro do status anterior.

### `/listar_jogos status`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `status` | int | 0, 1, 2, 3 ou 4 |

**Resposta:** pública.

1. Status inválido → `❌ Status inválido. Use apenas: 0, 1, 2, 3 ou 4.`
2. `get_jogos_por_status(status)` → `SELECT … WHERE status = ? ORDER BY partida_data ASC`.
3. Vazio → `📭 Nenhum jogo encontrado com esse status.`
4. Embed `Quack Bet • Jogos {Cadastrados|Postados|Palpites encerrados|Finalizados|Arquivados}` com **até 20** jogos: confronto e `📅 {data} | 🆔 {partida_id} {message_id}`.

Útil para descobrir o `partida_id` antes de `/registrar_resultado` (status 2) ou `/arquivar_jogo`, para conferir se o `message_id` foi gravado e para conferir os arquivados.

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
3. Texto: `📊 **Palpites do jogo {id}:**` + uma linha `• <@user> → \`palpite\`` por palpite.

### `/atualizar_usuario` (desativado)

Está comentado no Cog. A função de banco `atualizar_usuario(user_id, pontos, acertos)` continua existindo: sobrescreve os totais de um usuário existente.

---

## Rotinas automáticas

### `postar_jogos()` — a cada hora, em `:00`

1. `get_jogos_postagem()`:
   - Chama `catalogar_novos_jogos()`.
   - Seleciona jogos `status = 0`, `message_id IS NULL` e `partida_data >= agora` (Brasília), ordenados por data. O filtro de `message_id` evita repostar jogos já postados manualmente.
   - Não altera o banco.
2. No canal `ESPORTES_CHANNEL_ID`, para cada jogo:
   - Embed: confronto, data e rodapé `ID: {partida_id}`.
   - Reações `1️⃣`, `🇪`, `2️⃣`.
   - `atualizar_message_id(partida_id, message.id)` grava o `message_id` e muda para **status 1** (filtrando por `partida_id`). Só depois do envio o jogo conta como postado; se o envio falhar, é tentado de novo na hora seguinte.

### `fechar_palpites()` — a cada hora, em `:00` e `:30`

1. `processar_palpites(bot)`:
   1. Pega o canal **fixo** `1374763664305029212`.
   2. Seleciona jogos `status IN (0, 1)` e `partida_data <= agora` (Brasília).
   3. Para cada jogo:
      - `fetch_message(message_id)`. Falha (mensagem apagada, `message_id` nulo…) → loga e **pula** o jogo, que continua em status 0 e é tentado de novo no próximo ciclo.
      - Para cada reação mapeada (`1️⃣→1`, `🇪→E`, `2️⃣→2`), itera os usuários, ignora bots, cria o usuário em `usuarios` se não existir, insere uma linha em `palpites` e incrementa o contador.
      - Reações com outros emojis são ignoradas.
      - `UPDATE jogos SET palpites_* = contagens, status = 2`.
2. Para cada jogo processado, envia no canal `ESPORTES_CHANNEL_ID` um embed "Os palpites desse jogo foram encerrados!" com a contagem de cada opção e rodapé `ID: {partida_id}`.

O palpite vale até o **horário de início** do jogo, com resolução de até 30 min (o fechamento só roda em `:00` e `:30`). Reações feitas entre o início do jogo e o próximo ciclo ainda contam.

### `ler_palpites_mensagem(bot, message_id)` — leitura sem gravar

Usada pelo site ([site.md](site.md)) para mostrar os palpites de jogos ainda abertos. Busca a mensagem no canal `ESPORTES_CHANNEL_ID`, lê as reações `1️⃣/🇪/2️⃣` (ignora bots e outros emojis) e devolve `[(user_id, palpite)]`. Não grava no banco nem muda status; lança exceção se o canal ou a mensagem não puderem ser lidos.

### `corrigir_message_ids()` — utilitário manual

Função de uso único em `quack_banco.py`, com um dicionário fixo `partida_id → message_id`. Não é chamada por nenhum comando.

---

## Pontos de atenção

1. **Postagem com várias horas de antecedência:** `postar_jogos` posta de uma vez todos os jogos futuros ainda não postados assim que são catalogados.
2. **Jogos sem `message_id` que já começaram** não são postados e continuam em status 0. `fechar_palpites` tenta buscá-los a cada ciclo e loga erro.
3. **Canais diferentes:** as reações são lidas do canal fixo `1374763664305029212`; o postar e o resumo usam `ESPORTES_CHANNEL_ID`. Os dois precisam ser o mesmo canal (ou a mensagem precisa estar no canal fixo).
4. **Mais de uma reação por usuário:** quem reage em `1️⃣` e `2️⃣` gera duas linhas em `palpites`, conta duas vezes no total e pode pontuar com qualquer um dos resultados.
5. **Sem atomicidade:** `registrar_resultado` grava `status = 3` e fecha a conexão antes de pontuar. Se `pontuar_usuarios` falhar, o jogo fica finalizado sem pontos e não pode ser registrado de novo.
6. **Clube ausente em `times_br.json`** → `None['emoji']` → exceção em qualquer embed daquele jogo (e o `print` de `processar_palpites` também quebra).
7. **Sem permissão:** qualquer membro pode catalogar, registrar resultados e listar palpites. `/arquivar_jogo` é o único comando com checagem de cargo (`quack mod`).
8. **`resultado` é case-sensitive**: `e` minúsculo é rejeitado.
9. **Banco por temporada depende de trocar a constante:** `usuarios.pontos`/`acertos` são acumulados e `jogos` não tem coluna de temporada. Se `TEMPORADA_QUACK_BET` (em `bancos.py`) não for trocada para 2027 antes de catalogar 2027, os jogos de 2027 somam em cima dos totais de 2026. Passo a passo em [docs/planejamento_brasileirao_2027.md](../../docs/planejamento_brasileirao_2027.md).
10. **Arquivar é irreversível pelo bot:** não há `/desarquivar_jogo`. Reverter exige editar o banco à mão, e o status anterior só está na linha `[arquivar_jogo]` do log. Fazer backup do `.db` antes de arquivar em produção.
11. **`/proximos_jogos` lista jogos arquivados com data futura:** o status 4 não entra em `fechar_palpites`, mas `/proximos_jogos` não filtra status.
