# Bancos SQLite em data/ por conteúdo
- Data: 2026-12-22 · Branch: develop
- Pedido: Mover os bancos SQLite da raiz para data/, separados por conteúdo: data/quack_bet/ (quack_bet_br_2026.db e futuros anos), data/copa/ (quack_bet_copa.db), data/tierlist/ (quack_tierlist.db), data/aniversario/ (aniversario_bobo.db), data/guess/ (game_guess.db). Centralizar os caminhos num módulo único usado pelo bot e pelo site (o site continua abrindo em mode=ro), criando as pastas na inicialização. quack_bet.db (sem uso) fica na raiz. A migração na produção (Square Cloud) será manual, antes do deploy: o bot não move arquivos, mas deve avisar no log se encontrar um banco na raiz e não na pasta nova, para não rodar com banco vazio sem perceber. Não alterar schema nem nome dos arquivos.
- Observação: há alterações não commitadas da execução 2026-12-22-times-2027-espn (usuário decidiu deixar pendente).

## Plano aprovado
## Entendimento
Os 5 bancos saem da raiz para data/<feature>/; caminhos num módulo único usado por bot e site (site em mode=ro). Pastas criadas na inicialização; bot não move arquivos; avisa no log se um banco está na raiz e não na pasta nova. Nomes de arquivo, schema e quack_bet.db (fica na raiz) não mudam. Migração na Square Cloud manual, antes do deploy. Working tree tem alterações não commitadas de outra execução (times 2027) — mexer só nas linhas indicadas.

## Perguntas ao usuário (recomendações)
1. Avisar também quando o banco existe nos dois lugares (raiz e data/)? Recomendação: sim, textos diferentes ("só na raiz" → "o bot vai usar um banco NOVO e vazio"; "nos dois" → "confira se o de data/ é o certo").
2. Nome do banco da temporada atual em src/utils/bancos.py como `ARQUIVO_QUACK_BET_DB = "quack_bet_br_2026.db"`; `quack_banco.QUACK_BET_DB` vira o caminho montado (import de bancos). Virada de temporada passa a ser em bancos.py.
3. Só avisar (não impedir o bot de subir) — conforme o pedido.

## Bot (dev-bot)
- `src/utils/bancos.py` (novo):
  - `RAIZ_PROJETO = Path(__file__).resolve().parents[2]`; `PASTA_DADOS = RAIZ_PROJETO / "data"`.
  - Pastas: `PASTA_QUACK_BET`, `PASTA_COPA`, `PASTA_TIERLIST`, `PASTA_ANIVERSARIO`, `PASTA_GUESS` (data/quack_bet, data/copa, data/tierlist, data/aniversario, data/guess).
  - Nomes (forma `*_DB = "...db"`, protegida pelo hook): `ARQUIVO_QUACK_BET_DB = "quack_bet_br_2026.db"`, `COPA_DB = "quack_bet_copa.db"`, `TIERLIST_DB = "quack_tierlist.db"`, `ANIVERSARIO_DB = "aniversario_bobo.db"`, `GUESS_DB = "game_guess.db"`.
  - Caminhos `Path`: `CAMINHO_COPA`, `CAMINHO_TIERLIST`, `CAMINHO_ANIVERSARIO`, `CAMINHO_GUESS`; `caminho_quack_bet(temporada)` = `PASTA_QUACK_BET / f"quack_bet_br_{int(temporada)}.db"`; `QUACK_BET_DB = PASTA_QUACK_BET / ARQUIVO_QUACK_BET_DB`.
  - `uri_somente_leitura(caminho)` = `caminho.as_uri() + "?mode=ro"`.
  - `preparar_pastas()`: mkdir(parents=True, exist_ok=True) em cada pasta.
  - `avisar_bancos_fora_de_data()`: confere os 4 fixos e todo `quack_bet_br_*.db` da raiz (quack_bet.db ignorado); print em destaque `[bancos] AVISO: ...` quando existe em RAIZ_PROJETO/<nome> e não na pasta nova (e, se aprovado, quando existe nos dois). Não move, não copia, não abre banco.
  - Não importa nada de src/ (sem import circular).
- `main.py`: no nível do módulo, após load_dotenv e antes de bot.run: `bancos.avisar_bancos_fora_de_data()` e `bancos.preparar_pastas()` (antes dos Cogs criarem schema; roda uma vez, não no on_ready).
- `src/quack_bet/quack_banco.py`: `QUACK_BET_DB = "quack_bet_br_2026.db"` (linhas 14-16 + comentário) → `from src.utils.bancos import QUACK_BET_DB` + comentário apontando a virada em bancos.py. `get_db_connection` igual (connect aceita Path).
- `src/quack_bet_copa/quack_copa_banco.py`: linha 13 → `sqlite3.connect(bancos.CAMINHO_COPA)`.
- `src/quack_tierlist/tierlist_banco.py`: linha 8 `DB_PATH` → `bancos.CAMINHO_TIERLIST` (só essa linha).
- `src/aniversario_bobo/aniversario_banco.py`: linha 5 `DB_PATH` → `bancos.CAMINHO_ANIVERSARIO`.
- `src/guess/users.py`: linha 5 → `sqlite3.connect(bancos.CAMINHO_GUESS)`.

## Site (dev-site), sem design
- `src/site/consultas.py`: `banco_quack_bet(temporada)` → `bancos.caminho_quack_bet(temporada)`; `_abrir_somente_leitura` → `sqlite3.connect(bancos.uri_somente_leitura(banco_quack_bet(temporada)), uri=True)`; docstring; `existe_banco` igual. Só essas linhas.
- `src/site/consultas_copa.py`: `DB_URI = bancos.uri_somente_leitura(bancos.CAMINHO_COPA)`.
- `src/site/consultas_projecao.py`: `DB_URI = bancos.uri_somente_leitura(bancos.CAMINHO_TIERLIST)` (só linha 11).
- `src/site/rotas.py`: sem mudança (linha 372 compara dois Path absolutos: True para 2026, False para 2027).

## Banco
- Sem schema, sem migração automática, sem renomear arquivos. Muda só onde o bot cria/abre: data/quack_bet/quack_bet_br_2026.db, data/copa/quack_bet_copa.db, data/tierlist/quack_tierlist.db, data/aniversario/aniversario_bobo.db, data/guess/game_guess.db. quack_bet.db na raiz, sem uso.
- Efeito colateral: banco ausente em data/ no start → CREATE TABLE IF NOT EXISTS cria banco vazio; Copa repopula selecoes/jogos do JSON (IDs podem não bater com produção); Guess zera tentativas (já acontece a cada start). Banco antigo na raiz intacto.
- Migração manual na Square Cloud antes do deploy: bot parado, criar as 5 pastas, mover os 5 arquivos (+ -wal/-journal se existirem), backup antes.
- Local: mover os bancos locais também (hook pede confirmação — esperado).
- .gitignore já cobre *.db em subpastas.

## Comandos/tarefas
Nenhum comando novo/alterado; src/schedule.py sem mudança; main.py ganha as duas chamadas.

## Precisa de site: sim (sem design)

## Como verificar (só cópias em C:\Users\bruno\AppData\Local\Temp\claude\s\305030494484\scratchpad)
1. py_compile de main.py, src/utils/bancos.py, quack_banco.py, quack_copa_banco.py, tierlist_banco.py, aniversario_banco.py, guess/users.py, site/consultas.py, consultas_copa.py, consultas_projecao.py.
2. Caminhos (só leitura): QUACK_BET_DB, caminho_quack_bet(2027), uri_somente_leitura(CAMINHO_COPA) sob <projeto>/data/...; URI começa com file:///C:/ e termina com ?mode=ro.
3. `consultas.banco_quack_bet(2026) == quack_banco.QUACK_BET_DB` True; 2027 False.
4. Cópia do working tree sem .db em `scratchpad\copia com espaco\` (testa espaço na URI); copiar os 6 .db para a raiz da cópia.
5. Na cópia, bancos só na raiz: avisar + preparar → 5 avisos, nenhum para quack_bet.db, 5 pastas criadas vazias.
6. Mover os 5 para as pastas da cópia → nenhum aviso; se aprovada a pergunta 1, cópia também na raiz → aviso "nos dois lugares".
7. Site na cópia: existe_banco(2026) True; get_ranking(2026, "acertos") com linhas; consultas_copa.get_db_connection() lê usuarios; get_projecao(2026) não None; existe_banco(2030) False sem criar data/quack_bet/quack_bet_br_2030.db; URI ro + CREATE TABLE falha "readonly database".
8. Bot na cópia: conexões de quack_bet, copa, tierlist, aniversário, guess abrem em data/... com SELECT COUNT(*) igual ao original.
9. Opcional Linux: passos 2 e 7.

## Riscos
Banco vazio em produção se a migração for esquecida (principal; aviso só no log; conferir log da Square Cloud por "[bancos] AVISO"); Copa repopulada com IDs diferentes; -wal/-journal; mover com bot ligado corrompe; hook pede confirmação ao criar bancos.py e editar QUACK_BET_DB (esperado); scripts avulsos sem main.py falham se a pasta não existir (hoje não há); conflito com alterações não commitadas — mexer só nas linhas indicadas.

## Decisões do usuário (Aprovação 1) — APROVADO
- Plano aprovado; nome do banco da temporada em src/utils/bancos.py (`ARQUIVO_QUACK_BET_DB`); virada de temporada passa a ser em bancos.py.
- Aviso também quando o banco existe nos DOIS lugares (raiz e data/), com o tamanho de cada arquivo (obrigatório pelo guardião). Dois textos: "só na raiz" (vai usar banco NOVO e vazio) e "nos dois lugares" (tamanhos, confira qual é o certo).
- Só avisar, não impedir o bot de subir.
- Mover os bancos locais para data/ no fim da esteira (orquestrador, com backup no scratchpad e confirmação do hook pelo usuário).

## Condições do guardião — obrigatórias
1. Aviso nos dois casos (acima).
2. `avisar_bancos_fora_de_data()` no nível do módulo em main.py, antes de bot.run/Cogs; só `Path.exists()`/`stat()`, nunca abre/copia/move .db.
3. O aviso olha `RAIZ_PROJETO` e também `Path.cwd()` quando forem diferentes.
4. `existe_banco(2030)` do site não cria arquivo nem pasta; só `preparar_pastas()` (bot) cria pastas.
5. Testes só em cópias no scratchpad.
6. Migração manual na Square Cloud: parar bot → backup dos 6 .db → se houver *.db-journal, não mover (religar código antigo uma vez, parar) → criar 5 pastas → mover 5 arquivos com nome exato → deploy → ligar.
7. Pós-deploy: nenhuma linha "[bancos] AVISO" no log (se houver, parar antes de :00/:30 e da sincronização); conferir /ranking_quack_bet, site (ranking 2026, Copa, projeção), /listar_aniversarios.
8. Cópia de segurança dos .db locais no scratchpad antes de movê-los.

## Impacto nos dados
Guardião (etapa 2): LIBERADO COM CONDIÇÕES. Sem schema, SQL novo, rename ou regra de pontuação; muda só o local dos 5 bancos (reversível movendo de volta). Risco operacional: bot subir antes da migração manual cria bancos vazios em data/ (Quack Bet o mais grave; Copa repopula IDs). journal_mode=delete (sem -wal/-shm). Condições 1–8 no plano.

## Design escolhido
Não se aplica (site muda só caminhos, sem design).
## Sugestões de qualidade (aceitas / recusadas)
Aceitas (todas): Q1 nomes padronizados ARQUIVO_*_DB / CAMINHO_* (QUACK_BET_DB → CAMINHO_QUACK_BET; dev-bot + rotas.py pelo dev-site); Q2 wrapper banco_quack_bet removido (dev-site); Q3 PREFIXO_QUACK_BET (dev-bot; ARQUIVO_QUACK_BET_DB mantido literal).

## Incidente (orquestrador)
Às ~15:08 o orquestrador rodou `python -c "import ..., main"` para checar imports; main.py executa bot.run com o token real: o bot local conectou ~2 min (parado via TaskStop). Efeitos: bot.tree.sync global com as definições locais; possíveis respostas duplicadas de listeners; nenhuma tarefa agendada disparou; Cogs criaram 5 bancos vazios em data/ (Copa com 48 seleções + 8 jogos do JSON). Bancos reais da raiz intactos. Remediação: usuário reiniciou a produção (resync de comandos) e apagou os 5 bancos vazios. Memória criada: nunca importar main.py.
## Arquivos alterados
- Bot (dev-bot): src/utils/bancos.py (novo), main.py, src/quack_bet/quack_banco.py, src/quack_bet_copa/quack_copa_banco.py, src/quack_tierlist/tierlist_banco.py, src/aniversario_bobo/aniversario_banco.py, src/guess/users.py
- Site (dev-site): src/site/consultas.py, src/site/consultas_copa.py, src/site/consultas_projecao.py (rotas.py sem mudança)
- Guardião (etapa 6): APROVADO — condições 1–5 cumpridas; 6–8 operacionais (fim da esteira e deploy).
## Testes
Testador: PASSOU (15 verificações, cópia sem .env em caminho com espaço; main.py só py_compile/leitura). Imports, sem referências antigas, caminhos/URI (%20), comparação 2026/2027, aviso só na raiz (5, ignora quack_bet.db, mtime inalterado), preparar_pastas, aviso nos dois lugares com tamanhos, site em data/ (ro, existe_banco(2030) sem criar nada, readonly), rotas HTTP 200 (/, /2026, /copa, /api...), /2030 404, conexões do bot com contagens iguais (43/45/380/53/0).
Não testado: bot real/Discord, Square Cloud, cwd diferente da raiz.
## Revisão
Documentador: CLAUDE.md, README.md, arquitetura.md, quack_bet, quack_bet_aposta, quack_bet_copa, quack_tierlist, aniversario_bobo, aniversario_alerta, guess, site (.md, com bancos.py no paths:), docs/planejamento_brasileirao_2027.md.
Revisor: APROVADO. Menor: janela entre exists() e stat() em _tamanho (FileNotFoundError improvável no start).

## Migração local (orquestrador, aprovada pelo usuário)
Backup dos 6 .db em scratchpad/backup_bancos_2026-12-22; sem *.db-journal; 5 bancos movidos para data/<feature>/ (tamanhos e datas iguais); quack_bet.db na raiz; avisar_bancos_fora_de_data() sem nenhum aviso.
## Fora do escopo
| Etapa | Arquivo | Problema | Gravidade |
|---|---|---|---|
| 0 | — | Alterações pendentes da execução times-2027 no mesmo diff (decisão do usuário) | baixa |
| 1 | .claude/hooks/guardiao_dados.py | Padrão de nome de banco só reconhece X_DB = "...db" | baixa |
| 1 | src/quack_bet/quack_banco.py | from datetime import datetime duplicado | baixa |
| 1 | src/utils/triples_colors.py | Lê JSON por caminho relativo ao cwd | baixa |
| 1/2 | main.py | on_ready repetido recarrega extensões e pode duplicar o scheduler | média |
| 2 | src/quack_bet_copa/quack_copa_banco.py | Banco vazio repopula selecoes/jogos com IDs que podem não bater com produção | média |
| 2 | quack_bet.db (raiz) | Banco antigo sem uso pode ser confundido com o da temporada | baixa |
| 4 | src/quack_bet/quack_banco.py | Imports sem uso e datetime duplicado | baixa |
| 6 | src/utils/bancos.py | print de aviso sem flush=True (pode atrasar no log) | baixa |
| 6 | console Windows | Acentos dos avisos trocados em cp1252 (só exibição) | baixa |
| 9 | .claude/agents/guardiao-dados.md:19 | Cita QUACK_BET_DB (agora ARQUIVO_QUACK_BET_DB) e status 0–3 (existe 4) | média |
| 9 | .claude/rules/arquitetura.md | triples_colors.json por caminho relativo (não mudou) | baixa |
| 10 | src/utils/bancos.py | Janela exists()/stat() em _tamanho | baixa |
