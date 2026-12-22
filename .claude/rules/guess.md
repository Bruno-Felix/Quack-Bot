---
paths:
    - 'commands/guess.py'
    - 'src/guess/guess_logic.py'
    - 'src/guess/users.py'
    - 'src/utils/bancos.py'
    - 'src/guess/guess_idols.py'
    - 'src/data/guess_idols.json'
    - 'src/schedule.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Guess — Adivinhe o Idol

**Arquivo:** `commands/guess.py` — Cog `Guess`, modal `GuessModal`
**Lógica:** `src/guess/guess_logic.py`, `src/guess/users.py`, `src/guess/guess_idols.py`
**Banco:** `data/guess/game_guess.db` (`bancos.CAMINHO_GUESS`)
**Dados:** `src/data/guess_idols.json`

Há dois modos:

1. **Idol do dia** (`/guess_idol`, `!guess`): estilo "wordle". Cada usuário tem até 15 tentativas para descobrir o idol sorteado e recebe dicas a cada erro.
2. **Rodadas no chat** (`!gs`): rodadas de 60 s em que todos tentam no canal, com ranking de streak.

## Dados de idols

`guess_idols.py` carrega `src/data/guess_idols.json` na importação. Cada item tem o formato:

```json
{ "_id": "...", "name": "Kyehoon", "group": "KickFlip", "company": "JYP",
  "nationality": "Korea", "height": 0, "birthYear": 2004, "type": "Boy" }
```

- `guess_idols_list` é a lista completa.
- `idols_dict_list` é um dicionário `{name: idol}`. Nomes repetidos se sobrescrevem e fica valendo o último.
- Se o JSON não existir ou for inválido, o módulo tenta `static.guess_idols` (que não existe no repositório) e cai em uma lista vazia.
- `_normalize` (usada só no fallback) converte `height` para int, usando 0 quando falta.

### Sorteio (`get_random_idol`)

Sorteia um índice aleatório. Se o idol for `type == 'Boy'`, sorteia **mais uma vez**. O resultado favorece idols femininas, mas não as garante.

## Estado em memória (atributos de classe `Guess`)

| Atributo | Uso |
|---|---|
| `idol_of_the_day` | idol sorteado para o modo diário |
| `max_attempts_in_a_day = 15` | limite de tentativas |
| `have_guess_game_open` | trava global do `!gs` (um jogo por vez no servidor) |
| `streak_ranking` | `{Member: acertos}` da sessão de `!gs` |

## Schema (`game_guess.db`)

```sql
users (
  user_id           TEXT PRIMARY KEY,
  total_guesses     INTEGER DEFAULT 0,   -- na prática: nº de DIAS em que jogou
  correct_guesses   INTEGER DEFAULT 0,   -- nunca é incrementado
  last_guess_date   TEXT,                -- 'YYYY-MM-DD'
  attempts_the_day  INTEGER DEFAULT 0,
  is_correct_today  INTEGER DEFAULT 0
)
```

Índices da tupla usados no código: `[0] user_id`, `[1] total_guesses`, `[3] last_guess_date`, `[4] attempts_the_day`, `[5] is_correct_today`.

## Troca do idol do dia

`select_idol_guess_for_today()`:

1. Sorteia um novo idol para `Guess.idol_of_the_day`.
2. `daily_guess_reset()` zera `is_correct_today` e `attempts_the_day` de **todos** os usuários.
3. Se a lista estiver vazia, `idol_of_the_day = None` e o erro só é registrado no log.

Quando roda:

- na carga do Cog, ou seja, **a cada reinício do bot**;
- pelo `schedule.py` às **03:00, 15:00 e 21:00**, no horário local do servidor.

Ou seja, o "idol do dia" muda **3 vezes por dia**, e as tentativas são zeradas junto.

---

## `/guess_idol`

Abre o modal **"Adivinhe o Idol!"**, com um campo de texto obrigatório para o nome.

### Processamento (`user_guess_action`)

```mermaid
flowchart TD
    A[Envio do modal] --> B{usuário existe?}
    B -- não --> C[cria usuário]
    B -- sim --> D
    C --> D{is_correct_today == 1?}
    D -- sim --> R1["Parabéns!! Você já acertou hoje 🎉" (público)]
    D -- não --> E[increase_total_attempts: +1 só se last_guess_date != hoje]
    E --> F{attempts_the_day < 15?}
    F -- não --> R2["Você já usou todas as tentativas" + resposta em spoiler (efêmero)]
    F -- sim --> G[attempts_the_day += 1] --> H[check_guess]
```

`check_guess`:

1. Relê o usuário e monta "Você errou, mas ainda tem **{15 − attempts_the_day} tentativas**."
2. Procura o idol digitado em `idols_dict_list`, pelo **nome exato**, sem diferenciar maiúsculas.
   - Não encontrado → "Idol não encontrado!!". **A tentativa é consumida.**
3. Se o nome for igual ao do idol do dia, marca `is_correct_today = 1` e responde com um embed **público**: "Você Acertou!! Parabéns @user 🎉 Você cravou o idol do dia".
4. Se for diferente, gera as dicas comparando com o idol do dia:

| Atributo | Regra |
|---|---|
| 📏 Altura | tentado com `height == 0` → "ainda sem altura declarada ⚠️". Maior → "Mais baixo que X cm ❌". Menor → "Mais alto que X cm ❌". Igual → ✅ |
| 🎂 Nascimento | tentado mais novo → "Nasceu antes de X ❌". Mais velho → "Nasceu depois de X ❌". Igual → "Tem a mesma idade ✅" |
| 🌍 Nacionalidade | igual ✅ / diferente ❌ |
| 👥 Grupo | igual ✅ / diferente ❌ |
| 🏢 Empresa | igual ✅ / diferente ❌ |

A resposta de erro é **efêmera** e traz dois botões:

- **Tentar outra vez**: reabre o modal.
- **Ver lista de grupos**: lista efêmera `**Empresa** - grupo1, grupo2…`, gerada por `get_groups_by_company()`.

## `!guess` (prefixo)

Publica o embed "Quack - Adivinhe o Idol do Dia" com o botão **Adivinhar**, que abre o mesmo modal. Serve como painel fixo no canal.

## `!gs` (prefixo) — rodadas no chat

1. Se já há um jogo aberto (`have_guess_game_open`), responde "Já tem um jogo aberto" e encerra.
2. Loop de rodadas:
   1. Sorteia um idol e publica um embed com Altura, Nascimento, Nacionalidade e Empresa. O nome e o grupo não aparecem.
   2. Agenda o aviso "Faltam apenas 20 segundos!" para os 40 s.
   3. Durante **60 s**, escuta mensagens do canal:
      - qualquer mensagem de um não-bot marca que "alguém tentou";
      - texto igual ao nome (sem diferenciar maiúsculas) → reação ✅, +1 no `streak_ranking` do autor, embed "Você Acertou!!" com nome e grupo, e cancela o aviso;
      - texto diferente → reação ❌.
   4. Se ninguém acertar no tempo, publica "Tempo acabou!!" com a resposta.
   5. Se o ranking não está vazio, publica o embed "Streak 🏆" ordenado por acertos.
   6. Espera 10 s.
   7. Se **ninguém tentou** na rodada, zera o ranking, libera a trava e encerra. Senão, começa nova rodada.

---

## Pontos de atenção

- `correct_guesses` nunca é atualizado, e `total_guesses` conta dias, não tentativas.
- O reset de tentativas a cada reinício do bot permite "ganhar" tentativas extras.
- O fuso do `schedule` depende do servidor. Em UTC, 03:00/15:00/21:00 viram 00:00/12:00/18:00 em Brasília.
- Com `idol_of_the_day = None` (lista vazia), qualquer tentativa quebra com `TypeError`.
- Idols com `height == 0` como idol do dia geram dicas de altura enganosas.
- A comparação é **por nome**: homônimos de grupos diferentes contam como acerto, e o dicionário guarda só um deles.
- A lista de grupos pode passar de 2000 caracteres e falhar ao enviar.
- No `!gs`, uma exceção dentro do loop deixa `have_guess_game_open = True` até o próximo reinício. O `streak_ranking` usa o objeto `Member` como chave.
- O `!gs` compara a mensagem inteira com o nome: espaços extras ou o nome do grupo junto fazem a tentativa contar como erro.
