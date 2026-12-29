---
paths:
    - 'main.py'
    - 'src/schedule.py'
    - 'src/utils/**'
    - 'src/mentions.py'
    - 'requirements.txt'
    - 'squarecloud.config'
    - '.env.example'
---

# Arquitetura

## Inicialização (`main.py`)

1. Carrega o `.env` da raiz do projeto (`python-dotenv`).
   - Em seguida, no nível do módulo, chama `bancos.avisar_bancos_fora_de_data()` e `bancos.preparar_pastas()` (antes de `bot.run` e da carga dos Cogs). Importar ou rodar `main.py` sobe o bot real (`bot.run` no nível do módulo).
2. Cria `commands.Bot` com:
   - `command_prefix="!"` — usado pelos comandos de prefixo (`!guess`, `!gs`).
   - Intents: `default` + `message_content` (ler texto das mensagens — necessário para `message.py`, `social_links.py` e `!gs`) + `members` (cache de membros — usado em `get_user` nos aniversários).
3. No evento `on_ready`:
   1. `load_commands()` — percorre `os.listdir('commands')` e chama `bot.load_extension('commands.<arquivo>')` para **todo** `.py`. Cada arquivo precisa expor `async def setup(bot)`.
   2. `bot.tree.sync()` — sincroniza os slash commands **globalmente** (pode levar alguns minutos para aparecer no Discord).
   3. `bot.loop.create_task(scheduler_tasks(bot))` — inicia o agendador.
   4. Qualquer exceção é apenas impressa (`print(error)`).

### Ordem e efeitos colaterais na carga dos Cogs

O `__init__` de vários Cogs executa trabalho na carga:

| Cog | Efeito no `__init__` |
|---|---|
| `QuackBet` | `setup_quack_bet_database()` — cria tabelas em `quack_bet_2027_br.db` (`bancos.CAMINHO_QUACK_BET`) |
| `QuackTierlist` | `setup_tierlist_database()` — cria tabelas só no banco da `TEMPORADA_TIERLIST` (`quack_bet_2027_br_tierlist.db`) |
| `QuackBetCopa` | cria as tabelas que faltarem em `quack_bet_2026_copa.db`, sem inserir registros |
| `Guess` | cria tabela em `game_guess.db`; sorteia o idol do dia e **zera as tentativas de todos** |
| `AniversarioAlerta` / `AniversarioBobeira` | cria tabela em `aniversario_bobo.db`; inicia `tasks.loop` diário |
| `SocialLinks` | inicia loop de limpeza dos vínculos em memória |

## Agendador (`src/schedule.py`)

Usa a biblioteca `schedule` dentro de um loop assíncrono (`schedule.run_pending()` a cada 1 s). Cada job cria uma `asyncio.Task`.

Os Cogs são obtidos uma única vez com `bot.get_cog("<NomeDaClasse>")` no início do scheduler.

| Quando | Job | Documentação |
|---|---|---|
| diariamente `03:00`, `15:00`, `21:00` | `select_idol_guess_for_today()` — novo idol do dia + reset de tentativas | [guess.md](guess.md) |
| a cada hora, `:00` | `QuackBetApostas.rotina_quack_bet()` — sincroniza com a ESPN (pode apagar jogos adiados), edita mensagens, fecha, registra resultados, avisa e posta | [quack_bet_aposta.md](quack_bet_aposta.md) |
| a cada hora, `:30` | `QuackBetApostas.rotina_quack_bet(postar=False)` — o mesmo, sem postar | [quack_bet_aposta.md](quack_bet_aposta.md) |
| a cada hora, `:15` | `QuackTierlist.sincronizar_partidas()` | [quack_tierlist.md](quack_tierlist.md) |

Outras rotinas periódicas fora do `schedule.py`:

| Rotina | Mecanismo | Documentação |
|---|---|---|
| Aviso de aniversariantes, 10:00 (UTC-3) | `discord.ext.tasks.loop` | [aniversario_alerta.md](aniversario_alerta.md) |
| Limpeza de vínculos de links corrigidos (1 h) | `asyncio.create_task` + `while True` | [social_links.md](social_links.md) |

## Bancos de dados

SQLite, em `data/` na raiz do projeto. Os caminhos ficam centralizados em `src/utils/bancos.py` (bot e site; o caminho independe do diretório de trabalho). As 3 pastas (`data/quack_bet/`, `data/aniversario/`, `data/guess/`) são criadas por `bancos.preparar_pastas()` na inicialização. Arquivos `*.db` são ignorados pelo git.

Os bancos do Quack Bet ficam todos em `data/quack_bet/`, um arquivo por ano e competição, com o padrão `quack_bet_{ano}_{competicao}[_{sufixo}].db`:

| Arquivo | Tabelas | Feature |
|---|---|---|
| `data/quack_bet/quack_bet_2026_br.db` | `usuarios`, `jogos`, `palpites` | Quack Bet Brasileirão 2026 (temporada anterior; só o site lê) |
| `data/quack_bet/quack_bet_2027_br.db` | `usuarios`, `jogos`, `palpites` | Brasileirão 2027 (ativo; `bancos.TEMPORADA_QUACK_BET`; criado vazio pelo bot no start) |
| `data/quack_bet/quack_bet_2026_br_tierlist.db` | `partidas`, `votacoes`, `votos`, `tierlists` | Tierlist 2026, **congelada** (só leitura; [quack_tierlist.md](quack_tierlist.md)) |
| `data/quack_bet/quack_bet_2027_br_tierlist.db` | `partidas`, `votacoes`, `votos`, `tierlists` | Tierlist 2027 (ativa; `bancos.TEMPORADA_TIERLIST`; criado pelo bot) |
| `data/quack_bet/quack_bet_2026_copa.db` | `usuarios`, `selecoes`, `jogos`, `palpites`, `apostas_copa` | Quack Bet Copa (`bancos.TEMPORADA_COPA`) |
| `data/guess/game_guess.db` | `users` | Guess de idol |
| `data/aniversario/aniversario_bobo.db` | `aniversario_bobo` | Aniversários |

`quack_bet.db` (sem uso) fica na raiz e é ignorado pelo aviso.

**Cópia dos palpites apagados:** `data/quack_bet/quack_bet_2027_br_palpites_apagados.jsonl` (`bancos.CAMINHO_PALPITES_APAGADOS`, ao lado do banco ativo) não é um banco: guarda os jogos adiados que o bot apaga, com os IDs do Discord ([quack_bet_aposta.md](quack_bet_aposta.md#jogos-adiados)). Fica fora do git (`data/quack_bet/*.jsonl`). É criado na primeira exclusão. No deploy, não sobrescreva o do servidor, e inclua-o no backup periódico. Roteiro em [docs/planejamento_brasileirao_2027.md](../../docs/planejamento_brasileirao_2027.md#jogos-adiados-issue-29).

**Aviso no log:** `bancos.avisar_bancos_fora_de_data()` olha a raiz do projeto e o diretório de trabalho e imprime `[bancos] AVISO: ...` quando encontra um banco com nome ou local antigo: `quack_bet_br_{ano}.db`, `quack_bet_copa.db`, `quack_tierlist.db`, `aniversario_bobo.db`, `game_guess.db` (raiz/diretório de trabalho) e os locais intermediários `data/quack_bet/quack_bet_br_{ano}.db`, `data/copa/quack_bet_copa.db`, `data/tierlist/quack_tierlist.db`. Se só existe o antigo, avisa que "o bot vai usar um banco NOVO e vazio" no nome novo; se existem os dois, mostra o tamanho de cada (o bot usa o novo). Só usa `exists()`/`stat()`: nunca abre, copia ou move arquivos.

**Migração manual (Square Cloud):** com o bot parado e backup de todos os `.db` feito (sem `*.db-journal`/`-wal`/`-shm` pendentes):
1. Criar `data/quack_bet/`, `data/aniversario/` e `data/guess/`.
2. `quack_bet_br_2026.db` → `data/quack_bet/quack_bet_2026_br.db`.
3. `quack_bet_copa.db` → `data/quack_bet/quack_bet_2026_copa.db`.
4. Enviar o `quack_tierlist.db` **local** (votação 1, a tierlist oficial de 2026) como `data/quack_bet/quack_bet_2026_br_tierlist.db`; o `quack_tierlist.db` da produção vira `quack_tierlist.db.bak`.
5. `aniversario_bobo.db` → `data/aniversario/` e `game_guess.db` → `data/guess/`.
6. Fazer o upload do código **sem** `data/`, `*.db` e `backup_bancos/` (não há `.squarecloudignore`, então um zip com `data/` sobrescreveria os bancos), deploy e ligar.
7. Conferir que o log não tem `[bancos] AVISO` (se tiver, parar antes de `:00`/`:30`), que `quack_bet_2027_br_tierlist.db` foi criado e testar `/tierlist temporada:2026`, `/2026`, `/2026/projecao`, `/copa`, `/projecao`.

Se o deploy for feito antes da migração, os Cogs criam bancos vazios com os nomes novos (o da Copa fica com as tabelas vazias, e só o backup recupera os dados).

Padrão de acesso em todas as features:

```python
conn, cursor = get_db_connection()
cursor.execute("... ? ...", (param,))
conn.commit()
conn.close()
```

- SQL cru com parâmetros `?`.
- Schema criado com `CREATE TABLE IF NOT EXISTS` na carga do Cog.
- Não há migrations. As alterações automáticas de schema são as colunas `apostas_copa.finalizada` e `jogos.rodada` (banco ativo do Quack Bet), via `PRAGMA table_info` + `ALTER TABLE`.
- Em geral não há transações entre funções: uma operação que chama duas funções de banco pode ficar pela metade se a segunda falhar. A exceção é o [registro do resultado](quack_bet_aposta.md#registro-do-resultado), uma transação única nos bancos dos palpites e da tierlist (`ATTACH`).

**Banco dos palpites e da tierlist andam juntos:**
- os dois precisam estar em `PRAGMA journal_mode` = `delete` (em `wal`, `memory` ou `off` o bot recusa registrar resultados);
- o da tierlist da temporada ativa precisa existir;
- backup e restauração são sempre dos dois ao mesmo tempo, com o bot parado. Restaurar só um deixa pontos e placares da projeção em desacordo.

## Utilitários compartilhados

### `src/utils/bancos.py`
Caminhos dos bancos. Constantes de nome: `COMPETICAO_BRASILEIRAO` (`"br"`), `COMPETICAO_COPA` (`"copa"`), `SUFIXO_TIERLIST` (`"tierlist"`). Temporadas ativas: `TEMPORADA_QUACK_BET` (2027), `TEMPORADA_TIERLIST` (2027) e `TEMPORADA_COPA` (2026). Funções: `nome_banco(ano, competicao, sufixo=None)`, `caminho_banco(...)`, `caminho_brasileirao(ano)`, `caminho_tierlist(ano)`, `caminho_copa(ano)`. Atalhos: `CAMINHO_QUACK_BET`, `CAMINHO_PALPITES_APAGADOS`, `CAMINHO_COPA`, `CAMINHO_ANIVERSARIO`, `CAMINHO_GUESS` (mais `RAIZ_PROJETO`, `PASTA_DADOS`, `PASTA_QUACK_BET`). Conexão somente leitura: `uri_somente_leitura(caminho)` (URI `?mode=ro`) e `conectar_somente_leitura(caminho)` (nunca cria nem altera o arquivo; levanta `sqlite3.OperationalError` se ele não existe), usadas pelo site, pela tierlist (anos antigos, votações fechadas e Ranking da Tierlist), pela leitura dos status do Quack Bet para esse ranking e por leituras do registro de resultado. Escrita sem criar o arquivo: `uri_escrita_sem_criar(caminho)` (`?mode=rw`) e `conectar_sem_criar(caminho)`, usadas pelo registro de resultado. Também `preparar_pastas()` e `avisar_bancos_fora_de_data()`. Não importa nada de `src/` (evita import circular).

A **virada do Quack Bet** é trocar `TEMPORADA_QUACK_BET` (hoje já em 2027): o bot cria o banco do ano novo vazio no próximo start e os anteriores ficam intactos no disco. A virada da tierlist é `TEMPORADA_TIERLIST` (ver [quack_tierlist.md](quack_tierlist.md)). O site imprime `[temporadas] AVISO` ao iniciar se as temporadas não combinarem (ver [site.md](site.md)); o roteiro de deploy da virada de 2027 está em [docs/planejamento_brasileirao_2027.md](../../docs/planejamento_brasileirao_2027.md). Trocar qualquer `TEMPORADA_*` muda o arquivo que o bot abre, por isso o hook do guardião de dados pede confirmação.

### `src/utils/rodadas_br.py`
Rodada de cada jogo pela tabela da CBF, para o bot e o site; não importa Discord nem abre bancos. `RODADAS_POR_TEMPORADA` liga o ano ao JSON em `src/data/` (só `rodadas_br_2027.json`). `carregar_rodadas(temporada)` devolve `{(mandante, visitante): rodada}`, com cache (`{}` sem arquivo cadastrado; `OSError`/`ValueError` se ausente ou inválido). `rodada_do_jogo(casa, visitante, temporada)` devolve `int` ou `None`, e só avisa no log (`[rodadas] AVISO`) em caso de erro. `texto_com_rodada(rodada, texto)` monta `Rodada N · texto` e devolve o texto intacto sem rodada.

### `src/utils/datas.py`
`formatar_data(valor, horario_confirmado=True)` formata `YYYY-MM-DD HH:MM:SS` como `dd/mm/aaaa HH:MM`, ou `dd/mm/aaaa · horário a definir`. Valor fora do formato volta como veio, e vazio vira `-`. Usada pelo `/proximos_jogos` e pelo filtro `data` do site.

### `src/utils/texto.py`
`chave_alfabetica(texto)`: chave de ordem alfabética sem diferenciar acentos nem maiúsculas. Usada pela tierlist, pelo Ranking da Tierlist e pelo site.

### `src/utils/links_site.py`
`link_site(caminho)` devolve `{SITE_URL}{caminho}` (sem barra duplicada), ou `None` sem `SITE_URL` começando por `http://` ou `https://`. Usada pelos links do `/tierlist pessoa` e do Ranking da Tierlist no `/ranking_quack_bet`.

### `src/utils/triples_colors.py`
`get_sort_triples_color()` devolve uma cor aleatória (int hex) para embeds. Carrega `src/data/triples_colors.json` (caminho **relativo ao diretório de trabalho**); se falhar, usa uma lista fixa de 24 cores.

### `src/mentions.py`
`get_users_by_reaction(bot, channel_id, message_id, emoji)` — devolve menções (`<@id>`) dos usuários não-bot que reagiram com um emoji. Importado em `message.py`, **não é chamado**.

### `src/utils/clubes_br.get_clube(clube_id, temporada)`
Clube por temporada (campos `nome`, `abreviacao`, `id`, `emoji`; comparação por `str(id)`): 2026 lê `times_br.json` (IDs do Cartola), 2027 lê `times_br_2027.json` (IDs da ESPN). Usado pelo Quack Bet, pela tierlist/projeção e pelo site. Detalhes em [quack_tierlist.md](quack_tierlist.md#clubes-por-temporada). `src/quack_bet/times.py` é uma lista antiga (formato da API do Cartola) e não é usada.

`nome_clube(id, temporada)` devolve o nome ou `Clube {id}`. `titulo_confronto(casa_id, visitante_id, temporada)` monta `{emoji} Casa x Visitante {emoji}`, omitindo o emoji que não existir.

O mesmo módulo tem `clubes_da_temporada(temporada)` (todos os clubes do JSON, usado na lista de clubes da votação), `arquivo_times(temporada)` (JSON da temporada) e `clubes_sem_cadastro(ids, temporada)` (IDs ausentes do cadastro, ordenados), usados pelo `/tierlist_sincronizar`.

## Variáveis de ambiente

| Variável | Uso | Obrigatória |
|---|---|---|
| `DISCORD_TOKEN` | Token do bot | Sim |
| `QUACK_BOT_CHANNEL_ID` | Canal do Quack Bot: Quack Bet (postagem, edição, fechamento e aviso), leitura dos palpites abertos pelo site, aviso de votação aberta da tierlist e `Music.hoje_diario` (rotina não agendada). Lida na importação dos módulos, sem valor padrão nem validação ao iniciar | Sim (Quack Bet) |
| `QUACK_BOT_BIRTHDAY_CHANNEL_ID` | Canal do aviso diário de aniversários | Para o alerta |
| `SITE_PORT` | Porta do site do Quack Bet (padrão 80, exigida pela Square Cloud). Ver [site.md](site.md) | Não |
| `SITE_CACHE_SECONDS` | Validade do cache das páginas do site (padrão 60; `0` desliga) | Não |
| `SITE_LIMITE_POR_MINUTO` | Acessos por IP por minuto no site (padrão 60; `0` desliga) | Não |
| `SITE_URL` | Endereço público do site (com `http://` ou `https://`), usado nos links do `/tierlist pessoa` e do `/ranking_quack_bet` (opção Tierlist); vazia ou sem o esquema, o embed sai sem link. Ver [quack_tierlist.md](quack_tierlist.md#tierlist-pessoa) | Não |
| `SOCIAL_LINK_VIEW_TIMEOUT_SECONDS` | Tempo dos botões do link corrigido (padrão 300) | Não |
| `SOCIAL_LINK_BINDING_TTL_SECONDS` | Tempo de vida dos vínculos original→corrigido (padrão 86400) | Não |
| `SOCIAL_LINK_CLEANUP_INTERVAL_SECONDS` | Intervalo da limpeza dos vínculos (padrão 3600) | Não |
| `JOGOS_CHANNEL_ID`, `JOGOS_REACTIONS_MESSAGE_ID` | Lidas, mas não usadas | Não |
| `NOTION_TOKEN`, `DATABASE_NOTION_ID`, `YOUTUBE_API` | Presentes no `.env.example`, sem uso no código | Não |

As variáveis `SOCIAL_LINK_*` não estão no `.env.example`.

## IDs fixos no código

| ID | Onde | O quê |
|---|---|---|
| `<:brasileirao:1417954810803523795>` | `quack_bet.py`, `quack_bet_aposta.py`, `sincronizar_rodadas.py` | Emoji nos títulos |
| Emojis de clubes | `src/data/times_br.json` (2026) e `times_br_2027.json` (2027) | `emoji` de cada clube |
| Emojis de reação | `commands/message.py` | Reações automáticas |

O bot assume **um único servidor**: `bot.guilds[0]`.

## Dependências (`requirements.txt`)

Em uso: `discord.py`, `requests`, `python-dotenv`, `Pillow`, `numpy`, `opencv-python`, `bs4`, `schedule`, `aiohttp-jinja2` (templates do [site](site.md)). `aiohttp` vem junto com o discord.py e serve o site.

Sem uso no código atual: `pyshorteners`, `pandas`, `notion_client`, `google-api-python-client`.

## Pontos de atenção gerais

- **Fuso do `schedule`**: a lib usa o horário local da máquina. Se o servidor da Square Cloud estiver em UTC, `03:00/15:00/21:00` não são horários de Brasília.
- **Chamadas HTTP síncronas** (`requests`) dentro de funções `async` (calendário, imagens) bloqueiam o event loop enquanto respondem. A consulta à ESPN do Quack Bet e da tierlist roda em `asyncio.to_thread`.
- **`on_ready` pode disparar de novo** em reconexões. Nesse caso `load_extension` lança `ExtensionAlreadyLoaded`, cai no `except` e o scheduler não é recriado (comportamento seguro, mas silencioso).
- **Se um Cog falhar ao carregar, o bot fica pela metade:** a exceção interrompe `load_commands` e cai no `except` do `on_ready`. Os Cogs seguintes não carregam, os comandos não sincronizam e o agendador não inicia, então os palpites não são postados nem fechados. O processo continua ligado, e os Cogs já carregados respondem. O log mostra a mensagem do erro, sem o traceback; como o nome de cada Cog é impresso antes da carga, **o último nome listado é o que falhou**. "Schedule Sincronizado!!" no log confirma que tudo carregou. Depois de corrigir, reinicie o bot: uma reconexão não refaz a carga.
- **Comandos de admin sem checagem de permissão**: qualquer membro pode catalogar jogos e abrir ou fechar a tierlist. Só `/registrar_resultado`, `/arquivar_jogo` e o temporário [`/sincronizar_rodadas`](sincronizar_rodadas.md) exigem o cargo `quack mod`.
