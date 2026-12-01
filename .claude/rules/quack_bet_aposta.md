---
paths:
    - 'commands/quack_bet_aposta.py'
    - 'src/quack_bet/quack_banco.py'
    - 'src/quack_bet/endpoints_get_jogos.py'
    - 'src/quack_bet/times.py'
    - 'src/data/times_br.json'
    - 'src/schedule.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Quack Bet (Brasileirão) — Operação e Pontuação

**Arquivo:** `commands/quack_bet_aposta.py` — Cog `QuackBetApostas`
**Lógica/dados:** `src/quack_bet/quack_banco.py`, `src/quack_bet/endpoints_get_jogos.py` · banco `quack_bet.db`
**Variável:** `ESPORTES_CHANNEL_ID`

Os usuários palpitam **vitória do mandante (1)**, **empate (E)** ou **vitória do visitante (2)** reagindo à mensagem de cada jogo. Quem acerta ganha pontos inversamente proporcionais à popularidade do palpite.

## Schema (`quack_bet.db`)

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

```mermaid
stateDiagram-v2
    [*] --> 0: /catalogar_jogos
    0 --> 1: postar_jogos (automático, a cada hora :00)
    0 --> 2: fechar_palpites (jogo postado manualmente, com message_id gravado)
    1 --> 2: fechar_palpites (lê reações quando partida_data passou)
    2 --> 3: /registrar_resultado
```

> O ciclo normal é **0 → 1 → 2 → 3**. `processar_palpites` aceita `status IN (0, 1)` para continuar fechando jogos postados manualmente (status 0 com `message_id` gravado).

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
4. Embed (cor `0x1abc9c`): confronto, resultado, `"{acertadores} usuários ganharam **{pontos} pontos**"` (pontos **por acertador**) e rodapé `ID: {partida_id}`, igual ao da postagem e do fechamento, para rastrear as mensagens do mesmo jogo.

#### Pontuação

`pontuar_usuarios(id, resultado)`:

```
total            = palpites_clube_casa + palpites_empate + palpites_clube_visitante
acertos_result   = contador do resultado correto
pontos           = round(total / acertos_result, 2)
```

- Se ninguém acertou (`acertos_result == 0`) → nada é distribuído (`pontos_distribuidos = 0`, `acertadores = 0`).
- Cada `palpites.user_id` com `jogo_id = id` e `palpite = resultado` recebe `pontos += pontos` e `acertos += 1`.
- Palpite menos popular vale mais. Exemplos:

| Casa | Empate | Visitante | Resultado | Pontos por acertador |
|---|---|---|---|---|
| 8 | 1 | 1 | 1 | 10/8 = **1.25** |
| 8 | 1 | 1 | E | 10/1 = **10.00** |
| 5 | 5 | 0 | 2 | **0** (ninguém acertou) |

### `/listar_jogos status`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `status` | int | 0, 1, 2 ou 3 |

**Resposta:** pública.

1. Status inválido → `❌ Status inválido. Use apenas: 0, 1, 2 ou 3.`
2. `get_jogos_por_status(status)` → `SELECT … WHERE status = ? ORDER BY partida_data ASC`.
3. Vazio → `📭 Nenhum jogo encontrado com esse status.`
4. Embed `Quack Bet • Jogos {Cadastrados|Postados|Palpites encerrados|Finalizados}` com **até 20** jogos: confronto e `📅 {data} | 🆔 {partida_id} {message_id}`.

Útil para descobrir o `partida_id` antes de `/registrar_resultado` (status 2) e para conferir se o `message_id` foi gravado.

### `/listar_usuarios`

**Resposta:** pública.

1. `get_usuarios()` → `SELECT id, pontos, acertos FROM usuarios ORDER BY pontos DESC, acertos DESC`.
2. Vazio → `📭 Nenhum usuário encontrado.`
3. Embed `Quack Bet • Usuários` com **até 20** usuários: `"{n}. Usuário ID: {id}"` / `⭐ Pontos | 🎯 Acertos`. Mostra o ID cru, sem nome.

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
7. **Sem permissão:** qualquer membro pode catalogar, registrar resultados e listar palpites.
8. **`resultado` é case-sensitive**: `e` minúsculo é rejeitado.
