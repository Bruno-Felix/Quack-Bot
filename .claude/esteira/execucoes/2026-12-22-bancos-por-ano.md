# Bancos do Quack Bet por ano e competição (tierlist separada por temporada)
- Data: 2026-12-22 · Branch: develop
- Pedido (usuário): "2026 não irei mexer mais, quero manter assim. Fixado essa tier e essas previsões e acabou. Aí criar para 2027 o processo de votação normal. Dito isso, quero trazer tierlist.db e copa.db para dentro de /quack_bet, ficando 5: quack_bet_2026_br, quack_bet_2026_br_tierlist, quack_bet_2026_copa, quack_bet_2027_br, quack_bet_2027_br_tierlist. Ficou claro que tier list de um ano não entra no mesmo banco que do outro ano. Tudo separado e fácil de gerenciar. Padronize esse padrão de nome. Faça."
- Contexto: há alterações não commitadas das execuções 2026-12-22-times-2027-espn e 2026-12-22-bancos-em-data (ainda sem deploy; a migração manual na Square Cloud ainda não foi feita).
- Decisões já tomadas na conversa:
  - Tierlist 2026 congelada: o quack_tierlist.db LOCAL (votação 1, user 'teste', fechada_em 2026-01-01, 20 clubes; 380 partidas iguais às da produção) é o oficial de 2026 e vai para a produção.
  - quack_bet_br_2026 correto é o da produção ("(1)", com 11 jogos arquivados, status 4); troca local ainda não autorizada.
  - Copa, aniversário e guess: local = produção.

## Plano aprovado
## Entendimento
Todos os bancos do Quack Bet em data/quack_bet/ com padrão único `quack_bet_{ano}_{competicao}[_{sufixo}].db`: quack_bet_2026_br, quack_bet_2026_br_tierlist, quack_bet_2026_copa, quack_bet_2027_br, quack_bet_2027_br_tierlist. Tierlist um arquivo por ano; 2026 congelada (bot só lê); votação normal (abrir/votar/fechar/sincronizar ESPN) no 2027. Aniversário e guess ficam em data/aniversario/ e data/guess/ com nomes atuais. ⚠️ Nunca importar/executar main.py.

## Perguntas ao usuário (recomendações)
1. Virada do Quack Bet: (A) agora, TEMPORADA_QUACK_BET=2027 (bot cria quack_bet_2027_br.db vazio; catalogação ainda Cartola encerrado — risco) ou (B, recomendado) só preparar o nome, TEMPORADA_QUACK_BET=2026; virada = uma linha junto com a catalogação via ESPN.
2. Estender o hook .claude/hooks/guardiao_dados.py com o padrão `\bTEMPORADA_(QUACK_BET|TIERLIST|COPA)\s*=` (o nome agora é montado por TEMPORADA_*, e o padrão `\w*_DB = "...db"` deixa de pegar a virada). Fora dos limites dos devs → orquestrador, com aprovação.
3. quack_tierlist.db da produção (só partidas 2026, sem votação) → backup e renomear para quack_tierlist.db.bak no servidor.
4. Cópias "(x)" locais → mover para backup_bancos/ fora de data/ (coberto por *.db no .gitignore), ou deixar.

## Bot (dev-bot)
- src/utils/bancos.py: COMPETICAO_BRASILEIRAO="br", COMPETICAO_COPA="copa", SUFIXO_TIERLIST="tierlist"; nome_banco(ano, competicao, sufixo=None) → f"quack_bet_{int(ano)}_{competicao}[_{sufixo}].db"; caminho_banco(...) = PASTA_QUACK_BET / nome_banco(...); atalhos caminho_brasileirao(ano), caminho_tierlist(ano), caminho_copa(ano) (leem PASTA_QUACK_BET na hora da chamada). TEMPORADA_QUACK_BET=2026 (virada aqui), TEMPORADA_TIERLIST=2027 (sai de endpoints_espn.py), TEMPORADA_COPA=2026. CAMINHO_QUACK_BET = caminho_brasileirao(TEMPORADA_QUACK_BET), CAMINHO_COPA = caminho_copa(TEMPORADA_COPA) (quack_banco.py e quack_copa_banco.py não mudam). Saem PASTA_COPA, PASTA_TIERLIST, PREFIXO_QUACK_BET, ARQUIVO_*_DB do Quack Bet/Copa/Tierlist, CAMINHO_TIERLIST, caminho_quack_bet. _PASTAS = quack_bet, aniversario, guess. avisar_bancos_fora_de_data(): tabela antigo→novo — raiz/cwd: quack_bet_br_{ano}.db (glob) → data/quack_bet/quack_bet_{ano}_br.db; quack_bet_copa.db → quack_bet_2026_copa.db; quack_tierlist.db → quack_bet_2026_br_tierlist.db; aniversario_bobo.db → data/aniversario/; game_guess.db → data/guess/; intermediários: data/quack_bet/quack_bet_br_{ano}.db, data/copa/quack_bet_copa.db, data/tierlist/quack_tierlist.db. Mensagens: só antigo → "o bot vai usar um banco NOVO e vazio em X; pare o bot e renomeie/mova"; os dois → tamanhos, bot usa o novo. Só exists()/stat(). Docstring com o padrão.
- src/quack_tierlist/tierlist_banco.py: DB_PATH sai; get_db_connection(temporada=bancos.TEMPORADA_TIERLIST): leitura/escrita só na temporada ativa; outros anos via uri_somente_leitura(caminho_tierlist(ano)) (nunca cria/escreve). setup_tierlist_database() só no banco ativo. salvar_partidas(temporada, ...) → ValueError se não for a ativa. Checagem de ID entre temporadas sai (um arquivo por ano; duplicata coberta pelo aviso >380). abrir_votacao, salvar_voto, fechar_votacao, get_votacao_aberta, usuario_ja_votou no banco ativo. contar_votantes(votacao_id, temporada=TEMPORADA_TIERLIST). get_tierlist_atual(temporada) abre o banco do ano, None se arquivo ausente/sem tabelas (OperationalError); votantes na mesma conexão/temporada. Saem get_temporadas() e get_temporada_atual(). Schema igual (coluna temporada redundante, sem migração).
- src/quack_tierlist/endpoints_espn.py: remover TEMPORADA_TIERLIST.
- commands/quack_tierlist.py: importar TEMPORADA_TIERLIST de src.utils.bancos; /tierlist padrão TEMPORADA_TIERLIST; temporada:2026 lê get_tierlist_atual(2026) (ro); contar_votantes(votacao["id"]) no ativo; ajustar docstring de sincronizar e a mensagem de /tierlist_sincronizar sobre "ID de outra temporada"; except ValueError continua.
- src/quack_bet/quack_banco.py: só o comentário da virada → bancos.TEMPORADA_QUACK_BET.

## Site (dev-site), sem design
- consultas_projecao.py: DB_URI sai; get_db_connection(temporada) abre uri_somente_leitura(caminho_tierlist(temporada)); get_projecao(temporada) repassa; ausente/sem tabelas → None.
- consultas.py: _abrir_somente_leitura usa bancos.caminho_brasileirao(temporada).
- consultas_copa.py: nada (CAMINHO_COPA → quack_bet_2026_copa.db); conferir.
- rotas.py (~373): banco_do_bot = temporada == bancos.TEMPORADA_QUACK_BET (ou equivalente). Nada visual.

## Banco
- Sem schema, sem dado reescrito; muda nome/local dos arquivos (hook pedirá confirmação).
- quack_bet_2026_br.db ← data/quack_bet/quack_bet_br_2026.db (prod: raiz quack_bet_br_2026.db); quack_bet_2026_copa.db ← data/copa/quack_bet_copa.db (prod: raiz quack_bet_copa.db; bot segue escrevendo); quack_bet_2026_br_tierlist.db ← data/tierlist/quack_tierlist.db LOCAL (oficial; bot só lê); quack_bet_2027_br_tierlist.db novo (setup no start + sincronização :15); quack_bet_2027_br.db só na virada.
- Migração local (orquestrador, backup + confirmação): renomear/mover os 3; cópias "(x)" conforme pergunta 4; remover data/copa e data/tierlist se vazias; quack_bet.db fica.
- Roteiro produção (antes do primeiro start da versão nova): backup → parar bot → criar data/quack_bet, data/aniversario, data/guess → quack_bet_br_2026.db → data/quack_bet/quack_bet_2026_br.db → quack_bet_copa.db → data/quack_bet/quack_bet_2026_copa.db → enviar quack_tierlist.db LOCAL como data/quack_bet/quack_bet_2026_br_tierlist.db (o da produção → quack_tierlist.db.bak) → aniversario_bobo.db → data/aniversario/, game_guess.db → data/guess/ → -wal/-shm/-journal junto → upload do código sem .db → deploy/start → log sem "[bancos] AVISO" e quack_bet_2027_br_tierlist.db criado → testar /tierlist temporada:2026, /2026, /2026/projecao, /copa, /projecao.

## Comandos/tarefas
/tierlist [temporada] padrão 2027, outro ano ro, ausente → "Ainda não há tierlist fechada em X"; abrir/votar/fechar/sincronizar só no ativo; schedule sem mudança.

## Precisa de site: sim (sem design)

## Como verificar (scratchpad; nunca importar main.py; apontar bancos.PASTA_QUACK_BET/RAIZ_PROJETO para cópias)
1. nome_banco dá os 5 nomes; atalhos em data/quack_bet/; preparar_pastas não cria copa/ nem tierlist/.
2. 2026 congelada: cópia como quack_bet_2026_br_tierlist.db; setup cria só o 2027; get_tierlist_atual(2026) = votação 1, 20 clubes, 1 votante; salvar_partidas(2026) → ValueError; get_tierlist_atual(2025) None sem criar arquivo; sha256 do 2026 idêntico, sem -journal/-wal.
3. Fluxo 2027 na cópia: partidas falsas com clubes de times_br_2027.json; abrir/votar/fechar; consenso; 2026 com mesmo hash.
4. Site: get_projecao(2026) com tierlist 2026; get_projecao(2027) vazio → None; existe_banco(2026) True; existe_banco(2027) False sem criar; consultas_copa lendo quack_bet_2026_copa.db; app aiohttp (sem bot) / /projecao /2026 /2026/projecao /2026/jogos /copa → 200.
5. Aviso: raiz falsa com nomes antigos (raiz e intermediários), casos "só antigo" e "os dois"; nada movido.
6. grep sem CAMINHO_TIERLIST, ARQUIVO_ (do quack bet/copa/tierlist), PREFIXO_QUACK_BET, caminho_quack_bet, PASTA_COPA, PASTA_TIERLIST, get_temporadas, get_temporada_atual, endpoints_espn.TEMPORADA_TIERLIST; py_compile.

## Riscos
Deploy antes da migração cria bancos vazios com os nomes novos (Copa populada do JSON); hook não pega troca de TEMPORADA_*; ids de votação reiniciam por arquivo (votacao_id sempre com temporada); abrir 2026 em ro sem arquivo → OperationalError deve virar "sem tierlist"; quack_bet_br_2026 local ≠ produção (troca pendente, fora do pedido).

## Decisões do usuário (Aprovação 1) — APROVADO
- Plano aprovado com as condições do guardião.
- Virada do Quack Bet: DEPOIS — TEMPORADA_QUACK_BET = 2026; quack_bet_2027_br.db NÃO é criado agora.
- Hook ampliado pelo orquestrador: TEMPORADA_(QUACK_BET|TIERLIST|COPA), COMPETICAO_*, SUFIXO_TIERLIST, PASTA_QUACK_BET e f-string `quack_bet_{`.
- Tierlist 2026 = quack_tierlist.db LOCAL (com a votação) → data/quack_bet/quack_bet_2026_br_tierlist.db. A cópia "quack_tierlist (1).db" (produção, sem votação) vai para backup_bancos/2026-12-22/. 2027 novo criado pelo bot.
- O quack_bet_br_2026.db local JÁ foi trocado pelo usuário pela versão da produção (sha 91dbee…, 369 status 3 + 11 status 4).
- quack_tierlist.db da produção → .bak no roteiro manual.

## Condições do guardião (obrigatórias)
- Backup local antes de renomear (3 bancos + cópia (1)) em backup_bancos/2026-12-22/; sha256 do tierlist oficial df6ed418b69164d2…
- Sem -journal/-wal/-shm antes de mover; remover data/copa e data/tierlist só se vazias.
- Tierlist: conexão de escrita só se temporada == TEMPORADA_TIERLIST; outros anos uri_somente_leitura + uri=True; setup/salvar_partidas/abrir/votar/fechar só no ativo (ValueError para outro ano); get_tierlist_atual/contar_votantes de outro ano numa conexão ro; sem arquivo → None, nunca criar.
- Testes: sha256 do 2026 igual antes/depois de setup, sync, /tierlist temporada:2026 e site; sem -journal; get_tierlist_atual(2025) não cria arquivo; nunca apontar PASTA_QUACK_BET para data/ real.
- Produção: mover os arquivos DA PRODUÇÃO (br, copa, aniversário, guess); do local só sobe o tierlist, já com o nome final, conferir sha256; upload sem data/, *.db, backup_bancos/ (não há .squarecloudignore); primeiro start só com tudo no lugar.
- Pós-deploy: sem "[bancos] AVISO"; data/quack_bet/ com 2026_br, 2026_copa (≈155 KB), 2026_br_tierlist, 2027_br_tierlist; sem 2027_br; 1ª sync :15 no 2027 com ~380 jogos; testar /tierlist temporada:2026, /ranking_quack_bet, /2026, /2026/projecao, /copa, /projecao.

## Impacto nos dados
Guardião (etapa 2): LIBERADO COM CONDIÇÕES (ver plano). Sem schema nem dado reescrito; renomeia/move 3 arquivos; cria quack_bet_2027_br_tierlist.db. Risco principal: ordem da migração/deploy e deploy por zip levando data/ (sem .squarecloudignore).
Hook ampliado pelo orquestrador (aprovado): TEMPORADA_(QUACK_BET|TIERLIST|COPA)=, COMPETICAO_*/SUFIXO_TIERLIST/PASTA_QUACK_BET=, "quack_bet_{". Testado com evento simulado (ask para TEMPORADA_QUACK_BET = 2027; nada para linha neutra).

## Design escolhido
Não se aplica (site sem mudança visual).
## Sugestões de qualidade (aceitas / recusadas)
Aceitas: Q1 clubes_sem_cadastro/arquivo_times em clubes_br (mensagem sem 'times_br_2027.json' fixo) — dev-bot; Q2 bancos.conectar_somente_leitura usado em tierlist_banco, consultas, consultas_projecao, consultas_copa — dev-bot + dev-site; Q3 contar_votantes/get_tierlist_atual: None só com arquivo ausente, outros OperationalError logados e propagados; Cog não mostra "(None votos)" — dev-bot; Q4 TEMPORADA_COPA em rotas.py — dev-site.
Recusada/não oferecida: Q5 functools.wraps (reintroduziria os erros do Pyright corrigidos antes).
## Arquivos alterados
- Bot (dev-bot): src/utils/bancos.py, src/quack_tierlist/tierlist_banco.py, src/quack_tierlist/endpoints_espn.py, commands/quack_tierlist.py, src/quack_bet/quack_banco.py (comentário)
- Site (dev-site): src/site/consultas.py, src/site/consultas_projecao.py, src/site/rotas.py
- Orquestrador: .claude/hooks/guardiao_dados.py (padrões TEMPORADA_*, COMPETICAO_*/SUFIXO_TIERLIST/PASTA_QUACK_BET, partes = ["quack_bet"...]; corrigido após ressalva do guardião)
- Guardião (etapa 6): APROVADO (2026 ro testado: INSERT forçado → readonly; setup só cria 2027; sha256 inalterado).
## Testes
Testador: PASSOU (cópia sem .env; main.py só py_compile). Imports e grep sem nomes removidos; 5 nomes; preparar_pastas só quack_bet/aniversario/guess; 2026 congelada (setup só cria 2027; leitura ok; salvar/abrir 2026 → ValueError; INSERT forçado → readonly; 2025 → None sem criar; sha256 df6ed418… inalterado; sem -journal); Q3 banco sem tabelas propaga erro; fluxo 2027 completo (380 jogos, rodada 5 com 40 disputados, votação 2 votantes, consenso 20); clubes_sem_cadastro/arquivo_times; site 200 (/, /projecao, /2026/*, /copa*), 404 (/2025); existe_banco(2027) False sem criar; aviso 8 casos "só antigo" e "os dois" sem mover; hook ask para TEMPORADA_QUACK_BET e partes=["quack_bet"...], nada para linha neutra/==.
Não testado: ESPN ao vivo, Discord, virada TEMPORADA_QUACK_BET=2027, bancos reais com nomes novos.
Permissões: a pedido do usuário, settings.local.json liberou Bash, PowerShell, Edit, Write, Read, Glob, Grep, WebFetch, WebSearch, Skill, Agent, SendMessage, TaskStop e MCPs em uso (hook do guardião mantido).
## Revisão
Documentador: CLAUDE.md, README.md, .claude/rules/{README,arquitetura,quack_tierlist,site,quack_bet,quack_bet_aposta,quack_bet_copa}.md, docs/planejamento_brasileirao_2027.md.
Revisor: APROVADO. Menores: /tierlist sem try/except para banco sem tabelas (comportamento Q3 escolhido); padrão do hook depende da escrita de nome_banco.

## Migração local (orquestrador)
Backup em backup_bancos/2026-12-22/ (4 arquivos, ignorado pelo git; sha256 do tierlist df6ed418… conferido); sem -journal. quack_bet_br_2026.db → data/quack_bet/quack_bet_2026_br.db; data/copa/quack_bet_copa.db → data/quack_bet/quack_bet_2026_copa.db; data/tierlist/quack_tierlist.db → data/quack_bet/quack_bet_2026_br_tierlist.db (sha igual); cópia "(1)" removida (está no backup); data/copa e data/tierlist removidas. avisar_bancos_fora_de_data(): nenhum aviso.
## Fora do escopo
| Etapa | Arquivo | Problema | Gravidade |
|---|---|---|---|
| 1 | .claude/agents/guardiao-dados.md | Lista nomes antigos dos bancos | baixa |
| 1 | commands/quack_bet_aposta.py / endpoints_get_jogos.py | Catalogação 2027 depende do Cartola encerrado | alta |
| 1 | quack_bet.db (raiz) | Banco antigo sem uso | baixa |
| 2 | (raiz) .squarecloudignore ausente | Deploy por zip levaria data/*.db e sobrescreveria a produção | alta |
| 2 | src/quack_bet_copa/quack_copa_banco.py | Banco ausente → Copa parcial recriada do JSON em silêncio | média |
| 2 | src/quack_bet/quack_banco.py | postar_jogos chama o Cartola encerrado toda hora | baixa |
| 4 | src/quack_tierlist/endpoints_partidas.py | Sem uso, ainda no repositório | baixa |
| 5 | src/site/consultas_copa.py | DB_URI fixo na importação (atrapalha testes) | baixa |
| 6 | src/quack_tierlist/tierlist_banco.py | Trocar TEMPORADA_TIERLIST com votação aberta a deixa presa em banco só leitura | baixa |
| 6 | src/utils/bancos.py | Ano 2026 fixo em _bancos_esperados (aviso só serve para esta migração) | baixa |
| 7 | src/site/rotas.py | tem_quack_bet abre conexão a cada requisição antes do cache | baixa |
| 7 | bancos.py / TEMPORADAS_BRASILEIRAO | Três fontes de "temporada atual" a virar juntas | baixa |
| 7 | src/site/rotas.py | Textos de COMPETICOES ("Brasileirão 27" etc.) fixos | baixa |
| 8 | src/quack_tierlist/tierlist_banco.py | Funções de votação usam sempre a temporada ativa global (acoplamento) | baixa |
| 9 | docs/planejamento_brasileirao_2027.md | Trechos desatualizados (site só 2027; virada parece passo único) | baixa |
| 9 | Operação | Sem .squarecloudignore (deploy por zip sobrescreve bancos) | média |
