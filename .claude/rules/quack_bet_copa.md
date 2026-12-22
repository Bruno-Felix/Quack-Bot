---
paths:
    - 'commands/quack_bet_copa.py'
    - 'src/quack_bet_copa/quack_copa_banco.py'
    - 'src/utils/bancos.py'
    - 'src/quack_bet_copa/palpite_views.py'
    - 'static/quack_bet/selecoes_copa.json'
    - 'static/quack_bet/jogos_grupos.json'
    - 'static/quack_bet/jogos_playoffs.json'
    - 'static/quack_bet/jogos_template.json'
    - 'static/quack_bet/classificacao_grupos_copa.json'
    - 'src/schedule.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Quack Bet da Copa do Mundo 2026

**Arquivos:** `commands/quack_bet_copa.py` (Cog `QuackBetCopa` + views de ranking), `src/quack_bet_copa/palpite_views.py` (painel de palpite), `src/quack_bet_copa/quack_copa_banco.py` (lógica e banco)
**Banco:** `data/quack_bet/quack_bet_2026_copa.db` (`bancos.CAMINHO_COPA`, `bancos.TEMPORADA_COPA` = 2026)
**Dados estáticos:** `static/quack_bet/*.json`
**Variável:** `ESPORTES_CHANNEL_ID`

A feature tem **dois jogos independentes**:

1. **Palpites por partida**: igual ao Quack Bet do Brasileirão. Os usuários reagem na mensagem do jogo, e quem acerta ganha **3 pontos fixos** no código atual (ver ponto de atenção 15).

Os dados também aparecem no site, em `/copa` (ver [site.md](site.md#páginas-da-copa)).
2. **Aposta da fase de grupos**: cada usuário monta uma aposta única com Líderes, Classificados e Lanternas pelo painel `/palpite_copa`. O ranking é por número de acertos, comparado com a classificação final dos grupos.

## Schema (`quack_bet_2026_copa.db`)

```sql
usuarios (
  id      TEXT PRIMARY KEY,     -- ID do Discord
  pontos  INTEGER DEFAULT 0
)

selecoes (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  nome      TEXT,
  grupo_id  TEXT,               -- 'A'..'L'
  tier      INTEGER,
  bandeira  TEXT                -- emoji
)

jogos (
  id                          INTEGER PRIMARY KEY AUTOINCREMENT,
  status                      INTEGER DEFAULT 0,   -- 0 cadastrado, 1 postado, 2 palpites encerrados, 3 finalizado
  partida_id                  INTEGER,             -- ID sequencial atribuído na carga
  partida_data                TEXT,                -- 'dd/mm/YYYY'
  partida_hora                TEXT,                -- 'HH:MM' (Brasília)
  selecao_mandante_id         TEXT,
  selecao_visitante_id        TEXT,
  grupo_id                    TEXT,                -- 'A'..'L' ou fase ('oitavas', ...)
  rodada_id                   TEXT,                -- 1..3 grupos; 4+ mata-mata
  palpites_selecao_mandante   INTEGER DEFAULT 0,
  palpites_empate             INTEGER DEFAULT 0,
  palpites_selecao_visitante  INTEGER DEFAULT 0,
  resultado                   TEXT,                -- '1' | 'E' | '2'
  message_id                  TEXT
)

palpites (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id  TEXT,
  jogo_id  INTEGER REFERENCES jogos(id),
  palpite  TEXT
)

apostas_copa (
  user_id        TEXT PRIMARY KEY,
  lideres        TEXT,      -- JSON: lista de selecoes.id
  classificados  TEXT,      -- JSON
  lanternas      TEXT,      -- JSON
  created_at     TEXT,      -- ISO, Brasília
  updated_at     TEXT,
  finalizada     INTEGER DEFAULT 0
)
```

A coluna `apostas_copa.finalizada` é adicionada com `ALTER TABLE` se o banco for antigo.

## Carga inicial (no `__init__` do Cog)

Roda a cada inicialização do bot:

1. **`setup_quack_bet_copa_database()`**: cria as tabelas.
2. **`popular_selecoes_copa()`** lê `static/quack_bet/selecoes_copa.json`, com 48 seleções nos campos `id`, `nome`, `continente`, `grupo`, `tier` e `bandeira`.
   - Pula itens sem `nome` e seleções cujo `nome` já existe.
   - **O `id` do JSON é ignorado.** O banco gera o ID por autoincremento, então os IDs só batem com o JSON (e com `classificacao_grupos_copa.json`) se a inserção for feita na ordem do arquivo, num banco vazio.
3. **`popular_jogos_copa()`** lê `static/quack_bet/jogos_playoffs.json`, com os 8 jogos das oitavas (`rodada: 5`).
   - Atribui `partida_id` sequencial **começando em 103**.
   - Se um `partida_id` já existe, o jogo é ignorado. A deduplicação é por posição no arquivo, não pelo conteúdo do jogo.
   - Formato de cada item: `{selecao_mandante_id, selecao_visitante_id, grupo, rodada, data 'dd/mm/YYYY', hora 'HH:MM'}`.

O JSON e o `partida_id` inicial são trocados no código a cada fase. `jogos_grupos.json` traz os 72 jogos da fase de grupos e `jogos_template.json` é um rascunho antigo.

Se algum JSON não existir, é lançado `FileNotFoundError` e o Cog inteiro não carrega.

---

## Parte 1 — Palpites por partida

```mermaid
stateDiagram-v2
    [*] --> 0: popular_jogos_copa (carga)
    0 --> 1: /postar_rodada_copa
    1 --> 2: fechar_palpites_copa (horário do jogo passou)
    2 --> 3: /registrar_resultado_copa
    3 --> 3: /adicionar_pontos_faltantes_copa
```

### `/postar_rodada_copa rodada`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `rodada` | int | 1 a 8 |

**Sem checagem de permissão.** As mensagens são enviadas **no canal onde o comando foi usado**.

1. Rodada fora de 1–8 → mensagem efêmera "A rodada deve ser 1, 2, 3, 4, 5 ou 6."
2. `postar_rodada_copa(rodada)` seleciona os jogos com `rodada_id = rodada` e `status = 0`, com JOIN nas seleções, ordenados por grupo.
3. Para cada jogo:
   - Embed `{bandeira} {Mandante} 🆚 {Visitante} {bandeira}`, descrição `📅 dd/mm/YYYY às HH:MM` + `Grupo X`, rodapé `Rodada: N | ID: partida_id`.
   - Reações **`1️⃣` e `2️⃣`**, sem empate, pensadas para o mata-mata.
   - `atualizar_message_id(partida_id, message.id)` grava o `message_id` e muda para **status 1**.

### `fechar_palpites_copa()` — automático, `:00` e `:30`

1. `processar_palpites_copa(bot)`:
   - Seleciona todos os jogos com `status = 1`.
   - Para cada um, monta `datetime` a partir de `partida_data` + `partida_hora` (`%d/%m/%Y %H:%M`, Brasília). Se ainda não chegou a hora, pula.
   - `fetch_message(message_id)` no canal `ESPORTES_CHANNEL_ID`. Em caso de falha, pula em silêncio e o jogo continua em status 1.
   - Lê as reações `1️⃣`→`1`, `🇪`→`E`, `2️⃣`→`2`, ignorando bots. Cria o usuário em `usuarios` se não existir, insere em `palpites` e conta.
   - `UPDATE jogos SET palpites_* = contagens, status = 2`.
2. Envia no canal de esportes um embed com o confronto, o grupo, a data e a contagem `1️⃣ / 🇪 / 2️⃣`.

### `/registrar_resultado_copa partida_id resultado`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `partida_id` | int | ID do rodapé |
| `resultado` | str | `1`, `E` ou `2` |

**Resposta:** pública. Sem checagem de permissão.

1. Resultado inválido → `❌ Resultado inválido…`
2. `registrar_resultado_copa`:
   - Jogo inexistente → `ValueError` "Partida X não encontrada."
   - `status != 2` → `ValueError` "… não pode receber resultado. Status atual: X"
   - `UPDATE jogos SET resultado = ?, status = 3`.
   - `pontuar_usuarios_copa(jogo_id, resultado)`: **cada acertador recebe +3 pontos**, um valor fixo que não depende da popularidade do palpite.
3. Embed verde com o resultado por extenso ("Vitória de {seleção}" ou "Empate") e `🏆 N usuário(s)`.

### `/adicionar_pontos_faltantes_copa partida_id pontos`

Correção manual: soma pontos extras a quem acertou um jogo já finalizado.

| Parâmetro | Tipo | Regra |
|---|---|---|
| `partida_id` | int | jogo com resultado registrado |
| `pontos` | int | > 0 |

1. `pontos <= 0` → `❌ A quantidade de pontos deve ser maior que zero.`
2. Jogo inexistente → erro. `status != 3` ou `resultado` nulo → "… ainda não possui um resultado registrado."
3. Cada `user_id` em `palpites` com `palpite = resultado` recebe `pontos += N`.
4. Embed azul com o resultado e `➕ N ponto(s) para X usuário(s)`.

**Não é idempotente:** cada execução soma de novo.

### `/jogos_sem_resultado_copa`

Lista os jogos com `status = 2` e `resultado IS NULL`, ordenados por data e hora. Nenhum → `✅ Não há jogos pendentes de resultado.` Caso contrário, mostra um embed vermelho com um campo por jogo (grupo, rodada, data e `ID`).

### `/jogos_copa [rodada] [grupo]`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `rodada` | int opcional | 1, 2 ou 3 |
| `grupo` | str opcional | A–L (normalizado para maiúsculo) |

1. Sem nenhum dos dois → mensagem efêmera com exemplos de uso.
2. Validações (efêmeras): rodada fora de 1–3, grupo fora de A–L.
3. `get_jogos(rodada, grupo)`: filtros dinâmicos, ordenados por rodada, grupo, data e hora.
4. Embed público `<:copa:…> Rodada N • Grupo X` com um campo por jogo.

### `/copa_meus_palpites rodada`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `rodada` | int | 1, 2 ou 3 |

Lista os palpites do próprio usuário na rodada (JOIN `palpites` × `jogos` × `selecoes`), com o emoji do palpite. Sem palpites → mensagem efêmera. Com palpites → embed **público**.

Os palpites só aparecem depois do fechamento (status 2), porque é nesse momento que as reações viram linhas em `palpites`.

### `/ranking_copa`

1. `get_ranking_copa()` → `SELECT id, pontos FROM usuarios ORDER BY pontos DESC, id`.
2. `fetch_user` para cada usuário. Em caso de falha, o nome vira `Usuário {id}`.
3. `RankingCopaView`: 15 por página, botões ⬅️/➡️, timeout 300 s. As linhas ficam no formato `🥇/🥈/🥉` ou `` `04` `` + `**nome** — N pontos`.

---

## Parte 2 — Aposta da fase de grupos

### Regras

- Prazo: até **11/06/2026 às 21h (Brasília)** (`PRAZO_PALPITE_COPA`). Depois disso nenhuma edição ou finalização é aceita.
- Categorias e quantidades **no banco** (`APOSTA_COPA_LIMITE`):

| Categoria | Significado | Limite no banco | Limite na view |
|---|---|---|---|
| `lideres` | 1º colocado do grupo | 4 | 4 |
| `classificados` | avança de fase, em qualquer posição | **12** | **8** |
| `lanternas` | último do grupo | 4 | 4 |

- Uma seleção não pode aparecer em mais de uma categoria.
- A aposta pode ser editada várias vezes. Depois de **finalizada**, não pode mais ser alterada.
- Cada usuário tem uma única aposta (`apostas_copa.user_id` é PK). Ela é criada vazia (`[]`) no primeiro acesso por `get_aposta_copa`.

### `/palpite_copa`

Abre, de forma **efêmera**, o embed do palpite (`construir_embed_palpite`) e a `PalpiteView` (timeout 600 s).

O embed mostra as instruções, as listas atuais (`- 🇧🇷 Brasil (Grupo C)`), o progresso `Lideres x/4 · Classificados x/8 · Lanternas x/4` e o rodapé `Status: Em andamento | Finalizado`. Com o prazo expirado e a aposta não finalizada, aparece também o campo "Prazo encerrado".

**Botões da `PalpiteView`** (só o dono pode interagir; todos bloqueiam após o prazo):

| Botão | Ação |
|---|---|
| Escolher Lideres | abre `CategoriaPalpiteView("lideres")`, efêmera |
| Escolher Classificados | abre `CategoriaPalpiteView("classificados")` |
| Escolher Lanternas | abre `CategoriaPalpiteView("lanternas")` |
| Finalizar Palpite | `finalizar_aposta_copa` |

Os três botões de categoria recusam se a aposta já estiver finalizada.

### `CategoriaPalpiteView` — seleção por categoria

- Timeout 300 s. Só o dono pode interagir, e nada é aceito após o prazo.
- **Filtro de opções** (`_filtrar_opcoes_para_categoria`):
  - `lideres`: todas as seleções.
  - `classificados`: remove as que já estão em `lideres`.
  - `lanternas`: remove as que estão em `lideres` ou `classificados`.
  - As seleções já escolhidas na própria categoria continuam visíveis.
- **Dois menus**, porque o Discord limita cada Select a 25 opções:
  - Menu A: grupos A–F.
  - Menu B: grupos G–L.
  - Cada menu aceita de 0 até `min(limite, nº de opções)` seleções e vem pré-marcado com as escolhas salvas.
- Cada Select grava sua escolha em memória (`escolhas_por_menu`) e só responde com `defer`.
- **Confirmar**:
  1. Une as escolhas dos dois menus e exige exatamente o limite da view.
  2. `salvar_categoria_aposta_copa(user_id, categoria, ids)`, que:
     - valida a categoria e o prazo;
     - remove IDs duplicados e exige exatamente o limite **do banco**;
     - recusa se a aposta já foi finalizada;
     - recusa se algum ID já está em outra categoria ("Ha selecoes repetidas em categorias diferentes");
     - grava a lista em JSON e atualiza `updated_at`.
  3. Responde "Palpite salvo com sucesso." ou `Erro: {mensagem}`.

### Finalizar

`finalizar_aposta_copa(user_id)`:

1. Recusa se o prazo expirou ou se a aposta já foi finalizada.
2. `validar_aposta_copa` exige quantidade exata em cada categoria (limites do banco) e nenhuma interseção entre as categorias. Os erros são concatenados, por exemplo `classificados:8/12 | duplicidade:lideres_lanternas`.
3. `finalizada = 1`.
4. No canal da interação, publica `<@user> finalizou o palpite da Copa.` com o embed "Palpite da Copa • Fechado". Erros de permissão são ignorados.
5. Responde de forma efêmera "Seu palpite foi registrado com sucesso."

### `/meus_palpites`

Mostra, de forma efêmera, o mesmo embed do painel, com o título "🏆 Meus Palpites da Copa". Se a aposta estiver finalizada, a descrição avisa que não pode mais ser alterada. Cria a aposta vazia se ainda não existir.

### `/ranking_acertos_apostas_copa`

1. Carrega `static/quack_bet/classificacao_grupos_copa.json`. Se o arquivo não existir, responde `❌ Erro: …`. O JSON contém:
   - `grupos` — classificação de cada grupo;
   - `primeiros_colocados` — 12 IDs;
   - `classificados` — 32 IDs: 24 diretos e os 8 melhores terceiros;
   - `ultimos_colocados` — 12 IDs;
   - campos auxiliares: `classificados_diretos`, `melhores_terceiros`, `terceiros_eliminados`.
2. Considera só as apostas com `finalizada = 1`.
3. Calcula os acertos por interseção de conjuntos:
   - `lideres ∩ primeiros_colocados`
   - `classificados ∩ classificados`
   - `lanternas ∩ ultimos_colocados`
4. Ordena por `total_acertos` decrescente e depois por `user_id`.
5. `RankingAcertosApostasCopaView` mostra 15 por página: `N acertos (🏆 líderes | ✅ classificados | 🔻 lanternas)`.

Essa pontuação **não** entra em `usuarios.pontos`. É um ranking separado.

---

## Pontos de atenção

1. **Limite de classificados divergente:** a view exige 8 e o banco exige 12. O Select só permite marcar até 8, então salvar classificados sempre falha ("classificados precisa ter exatamente 12 selecoes"). Com isso, **nenhuma aposta nova consegue ser finalizada** no código atual.
2. **`atualizar_message_id` filtra por `id`** (interno), mas recebe o `partida_id`. Só funciona se `jogos.id == jogos.partida_id` para aquele jogo.
3. **Canal de postagem × canal de leitura:** `/postar_rodada_copa` posta no canal em que foi usado, mas `fechar_palpites_copa` busca a mensagem em `ESPORTES_CHANNEL_ID`. Se o comando for usado em outro canal, o jogo fica preso em status 1.
4. **`/postar_rodada_copa` não responde à interação** (sem `defer` nem `send_message` no caminho de sucesso). O Discord mostra "A aplicação não respondeu", embora as mensagens sejam postadas.
5. **Mensagem de validação desatualizada:** o código aceita as rodadas 1–8, mas o texto diz "1, 2, 3, 4, 5 ou 6", e o `describe` diz "1 a 7".
6. **`/jogos_copa` e `/copa_meus_palpites` só aceitam as rodadas 1–3.** Não dá para consultar o mata-mata, e o filtro de grupo não aceita valores como `oitavas`.
7. **IDs de seleção dependem da ordem de inserção** (o `id` do JSON é ignorado). O ranking de acertos e os jogos referenciam esses IDs.
8. **`/adicionar_pontos_faltantes_copa` não é idempotente.**
9. **Mais de uma reação por usuário** gera vários palpites. O usuário pode pontuar com mais de um resultado e inflar o total.
10. **Embeds sem limite de campos:** com mais de 25 jogos, `/jogos_sem_resultado_copa` falha.
11. **Ranking vazio:** `RankingCopaView` mostra "Página 1/0" e uma descrição vazia.
12. **Botões dos rankings não restringem o autor:** qualquer pessoa pode paginar.
13. **Sem permissão** nos comandos de administração (postar, registrar e ajustar pontos).
14. Funções não usadas: `buscar_selecoes`, `get_todos_jogos`.
15. **Pontuação real diferente do código:** `pontuar_usuarios_copa` soma +3, mas os `usuarios.pontos` do banco batem exatamente com 1 ponto por acerto nos grupos, 2 nos 16 avos e oitavas e 3 das quartas em diante. O valor foi trocado no código ao longo da Copa. O site usa essa tabela (`consultas_copa.PONTOS_POR_RODADA`).
16. **Jogos duplicados das oitavas:** os IDs 105–110 (status 0, sem `message_id`) são cópias dos jogos 91–96, criadas pelo `popular_jogos_copa` rodando com outro `partida_id` inicial. O site os esconde.
