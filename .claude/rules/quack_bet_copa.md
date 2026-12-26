---
paths:
    - 'commands/quack_bet_copa.py'
    - 'src/quack_bet_copa/quack_copa_banco.py'
    - 'src/utils/bancos.py'
    - 'static/quack_bet/classificacao_grupos_copa.json'
---

# Quack Bet da Copa do Mundo 2026

**Arquivos:** `commands/quack_bet_copa.py` (Cog `QuackBetCopa` + `RankingCopaView`), `src/quack_bet_copa/quack_copa_banco.py` (conexão, schema e ranking)
**Banco:** `data/quack_bet/quack_bet_2026_copa.db` (`bancos.CAMINHO_COPA`, `bancos.TEMPORADA_COPA` = 2026)
**Dados estáticos:** `static/quack_bet/classificacao_grupos_copa.json` (lido só pelo site)

A Copa está **encerrada** e é só consulta: o `/ranking_copa` no bot e as páginas `/copa` no site (ver [site.md](site.md#páginas-da-copa)). Não há comando nem tarefa agendada para postar jogos, receber palpites ou apostas, fechar palpites ou registrar resultados.

## Inicialização

O `__init__` do Cog chama só `setup_quack_bet_copa_database()`:

- cria as tabelas que não existirem (`CREATE TABLE IF NOT EXISTS`);
- adiciona a coluna `apostas_copa.finalizada` com `ALTER TABLE`, se faltar.

O bot não insere registros. Se o arquivo do banco não existir, ele é criado com as tabelas vazias, e os dados da Copa só voltam com um backup.

## `/ranking_copa`

**Resposta:** pública.

1. `get_ranking_copa()` → `SELECT id, pontos FROM usuarios ORDER BY pontos DESC, id`.
2. `fetch_user` para cada usuário. Em caso de falha, o nome vira `Usuário {id}`.
3. `RankingCopaView`: 15 por página, botões ⬅️/➡️, timeout 300 s. As linhas ficam no formato `🥇/🥈/🥉` ou `` `04` `` + `**nome** — N pontos`.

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
  partida_id                  INTEGER,             -- ID usado nas URLs do site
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

## Aposta da fase de grupos

Cada usuário tem no máximo uma aposta em `apostas_copa`, com três categorias:

| Categoria | Significado | Escolhas |
|---|---|---|
| `lideres` | 1º colocado do grupo | 4 |
| `classificados` | avança de fase, em qualquer posição | 8 |
| `lanternas` | último do grupo | 4 |

O ranking de acertos aparece só no site, considera as apostas com `finalizada = 1` e é separado de `usuarios.pontos` (regra em [site.md](site.md#dados-da-copa-consultas_copapy)).

---

## Pontos de atenção

1. **Pontos por fase:** os `usuarios.pontos` do banco batem exatamente com 1 ponto por acerto nos grupos, 2 nos 16 avos e oitavas e 3 das quartas em diante. O banco não guarda o valor de cada jogo, e o site usa essa tabela (`consultas_copa.PONTOS_POR_RODADA`).
2. **Jogos duplicados das oitavas:** os IDs 105–110 (status 0, sem `message_id`) são cópias dos jogos 91–96. O site os esconde.
3. **IDs das seleções:** os jogos, as apostas e o `classificacao_grupos_copa.json` referenciam os IDs de `selecoes`, gerados por autoincremento. O JSON só vale para um banco com esses mesmos IDs.
4. **Ranking vazio:** `RankingCopaView` mostra "Página 1/0" e uma descrição vazia.
5. **Botões do ranking não restringem o autor:** qualquer pessoa pode paginar.
6. **Jogo sem resultado não anda:** não há como encerrar pelo bot um jogo que esteja com status 1 ou 2 no banco.
