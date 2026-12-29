# Quack Bot - Bobeira

Bot de Discord (discord.py) usado no servidor Bobeira. A principal funcionalidade é o **Quack Bet**: palpites de vitória/empate/derrota nos jogos do Brasileirão. Há também o Quack Bet da Copa 2026 (encerrado, só consulta por `/ranking_copa` e pelo site), tierlist dos times com projeção de pontos, site de visualização do Quack Bet, aniversários, guess de idols de K-pop, lançamentos de música e correção de links sociais.

Código, mensagens, comandos e commits são em **português**.

## Commits

**Nunca adicione o Claude como `Co-Authored-By` no commit**, nem outra assinatura do Claude em commits ou pull requests.

## Regra de trabalho

**Sempre crie um plano antes de implementar.** Antes de alterar qualquer código, apresente um plano (arquivos afetados, mudanças propostas, impacto no banco/comandos) e aguarde aprovação. Só implemente depois do OK.

## Tasks

Toda task é uma issue do GitHub criada com o template **Task** (`.github/ISSUE_TEMPLATE/task.md`), com estas seções, nesta ordem:

1. **Descrição:** o que deve ser feito e por quê.
2. **Tarefas:** os passos, em caixas `- [ ]`.
3. **Critérios de Aceitação:** como conferir que ficou pronto, em caixas `- [ ]`.

Ao criar uma issue pela linha de comando, siga a mesma estrutura.

## Esteira de desenvolvimento

Features e correções passam pela esteira **`/nova-feature <nº da issue ou pedido>`** (skill em `.claude/skills/nova-feature/`). A conversa principal orquestra os subagentes de `.claude/agents/`, escolhe só os que a task precisa e termina abrindo um PR para a `develop`:

- **Só docs:** `planejador` → ⛔ entrevista → ⛔ plano → `documentador` → `revisor` → PR
- **Bot e/ou site:** `planejador` → ⛔ entrevista → `guardiao-dados` → ⛔ plano → `designer-site` e ⛔ design (só se a aparência do site mudar) → `dev-bot` e/ou `dev-site` → `guardiao-dados` (diff), `analista-qualidade` e `testador` em paralelo → `documentador` → `revisor` → PR

O usuário aprova o plano, o design e qualquer mudança de dados. Merge e deploy são sempre dele.

- A aprovação do plano na esteira cumpre a regra de trabalho acima.
- **Entrevista:** antes de escrever o plano, o `planejador` levanta as decisões em aberto e a conversa principal pergunta ao usuário, em rodadas (skill `grill-me`, que também pode ser usada sozinha com `/grill-me`). Responder não aprova o plano.
- Cada etapa faz **só o que foi pedido**. Problemas encontrados fora do pedido vão para a seção "Fora do escopo" e são mostrados ao usuário, sem correção.
- **Pendências:** depois do PR, a esteira pergunta se o usuário quer conversar sobre os achados daquela execução. Cada um vira issue, é documentado em `docs/pendencias/` (um arquivo por pendência) ou é descartado. Para discutir as guardadas e transformá-las em task, use `/pendencias`. Nenhuma issue é criada sem o OK do usuário.
- Cada execução fica registrada em `.claude/esteira/execucoes/`, com o estado de cada etapa, para poder ser retomada.
- **Orca:** o `orca.yaml` prepara a worktree (`.claude/esteira/preparar_worktree.py`) e inicia a esteira com o número da issue. A worktree recebe cópias dos bancos, nunca o `.env`.
- Mudanças na própria esteira (agentes, hooks, skills, `orca.yaml`) são feitas fora dela, com plano aprovado.
- **Guardião de dados:** o hook `.claude/hooks/guardiao_dados.py` (em `.claude/settings.json`) vale para toda sessão. Ele bloqueia escrita direta em `.db` e pede confirmação antes de mudar schema, nome de banco, a temporada ativa de um banco (`TEMPORADA_QUACK_BET`, `TEMPORADA_TIERLIST`, `TEMPORADA_COPA`) ou o padrão do nome (`COMPETICAO_*`, `SUFIXO_TIERLIST`, `PASTA_QUACK_BET`), `FAIXAS_POR_TEMPORADA` ou `DELETE`, e antes de apagar, mover ou sobrescrever bancos ou a pasta `data/`. Edições em `.md` e em arquivos temporários não perguntam. Não tente contorná-lo.
- **Permissões:** o hook `.claude/hooks/liberar_docs.py` aprova sozinho `Edit` e `Write` nos `.md` de `.claude/rules/` e `.claude/esteira/execucoes/`. Use essas ferramentas neles, não o terminal, que pergunta. Agentes, hooks, skills e configurações continuam pedindo confirmação.
- **Documentação** (`CLAUDE.md`, `README.md`, `.claude/rules/`, `docs/`, `.github/*.md`) é responsabilidade do agente `documentador`.
- Regras de qualidade de código: skill `padrao-qualidade-quack`.
- Detalhes em `.claude/rules/README.md`.

## Rodando

```
pip install -r requirements.txt
python main.py
```

- Variáveis em `.env` (ver `.env.example`). Principal: `DISCORD_TOKEN`, `QUACK_BOT_CHANNEL_ID`. `SITE_URL` (opcional) é o endereço do site usado nos links do `/tierlist pessoa` e do ranking da Tierlist.
- Deploy na Square Cloud (`squarecloud.config`, `MAIN=main.py`).
- Não há testes automatizados.

## Estrutura

- `main.py` — cria o bot, carrega **todo** `.py` em `commands/` como extensão, sincroniza slash commands e inicia o scheduler.
- `commands/` — Cogs (cada arquivo tem `async def setup(bot)`). Comandos são `app_commands` (slash).
- `src/` — lógica e acesso a dados, separados por feature (`quack_bet/`, `quack_bet_copa/`, `quack_tierlist/`, `guess/`, ...).
- `src/site/` — site de visualização do Quack Bet (aiohttp + Jinja2), servido dentro do processo do bot pelo Cog `commands/site.py`, lendo os bancos em modo somente leitura.
- `src/schedule.py` — tarefas periódicas com a lib `schedule`, chamando métodos de Cogs via `bot.get_cog("NomeDoCog")`.
- `src/data/` — JSONs estáticos (ex.: `times_br.json` com clubes do Cartola, nomes e emojis, e `times_br_2027.json` com os da ESPN).
- `static/` — imagens, fontes, templates e o JSON de classificação da Copa (usado pelo site).

## Quack Bet (Brasileirão)

Arquivos: `commands/quack_bet.py`, `commands/quack_bet_aposta.py`, `src/quack_bet/quack_banco.py`, `src/quack_bet/resultados.py`, `src/quack_bet/endpoints_get_jogos.py`.

Fluxo:
1. **Sincronizar** — a temporada inteira vem da API da ESPN (`src/quack_bet/endpoints_get_jogos.py`). Jogos novos entram na tabela `jogos` (status 0); `partida_data` e `partida_id` são atualizados nos status 0 e 1, e só a data no status 2. O jogo é identificado pelo **confronto** (mandante x visitante). Jogos com palpites que foram adiados podem ser apagados (ver abaixo). A **rodada** (coluna `jogos.rodada`) não vem da ESPN, e sim de `src/data/rodadas_br_2027.json` (tabela da CBF, via `src/utils/rodadas_br.py`): é gravada só em jogo inserido ou recadastrado, e aparece nas mensagens do bot e no site. O comando temporário `/sincronizar_rodadas` (só `quack mod`) preenche os jogos antigos e deve ser removido depois do uso (`.claude/rules/sincronizar_rodadas.md`).
2. **Postar** — jogos com horário **confirmado** pela ESPN, até 5 dias antes, viram um embed no canal do Quack Bot (`QUACK_BOT_CHANNEL_ID`) com as reações `1️⃣` (casa), `🇪` (empate), `2️⃣` (visitante). O `message_id` é salvo no jogo.
3. **Fechar palpites** — jogos cuja `partida_data` já passou têm as reações lidas; cada reação vira uma linha em `palpites` e o jogo vai para status 2.
4. **Registrar resultado** — o **placar** é a única informação de resultado. O bot registra sozinho após o mesmo placar `STATUS_FULL_TIME` em duas consultas com 20 minutos ou mais; `/registrar_resultado partida_id gols_casa gols_visitante` (só cargo `quack mod`, a partir de 1h45 do início, com confirmação) faz na mão. O registro muda para status 3, pontua e grava o placar na projeção numa **única transação nos dois bancos**, é definitivo e sai no canal. Sem resultado 2h30 após o início, o bot avisa no canal.

Os passos 1 a 4 são uma rotina única (`rotina_quack_bet`, sob `asyncio.Lock`): a cada `:00` com postagem e a cada `:30` sem. `/catalogar_jogos` sincroniza sob a mesma trava, sem registrar resultados; o registro manual, `/arquivar_jogo` e `/sincronizar_rodadas` também a usam. Os horários confirmados ficam só em memória: após reiniciar, nada é postado até uma sincronização dar certo. Sem confirmação, o jogo com status 0 da temporada ativa aparece como "horário a definir" em `/proximos_jogos`, `/jogo/{id}` e `/api/jogo/{id}` (`quack_banco.horario_confirmado`; chame a função, sem importar `confrontos_confirmados`).

**Jogo adiado (status 1 ou 2):** até 5 dias de mudança, o jogo e os palpites ficam e só a data é atualizada (banco e mensagem). Com mais de 5 dias e horário confirmado, ou sem nova data, a sincronização (rotina ou `/catalogar_jogos`) **apaga o jogo e os palpites** após duas detecções separadas por 20 minutos ou mais, guarda uma cópia em `data/quack_bet/*.jsonl`, edita a mensagem antiga e, havendo data, recadastra o jogo para ser postado de novo. Proteções e casos em que não apaga em `.claude/rules/quack_bet_aposta.md`.

Status do jogo: `0=Cadastrado, 1=Postado, 2=Palpites encerrados, 3=Finalizado, 4=Arquivado`.

**Arquivado (4):** jogo sem resultado encerrado de vez (ex.: cancelado, ou adiado que o bot não apagou), via `/arquivar_jogo partida_id` (só cargo `quack mod`). Sai do fechamento de palpites, da postagem e do registro de resultado; os palpites ficam guardados e ninguém pontua. Não há comando para desarquivar.

Pontuação por **faixas de raridade**: quem acerta ganha pontos conforme a fração dos palpites do jogo que acertou o resultado, e +1 acerto. As faixas ficam em `FAIXAS_POR_TEMPORADA` (`src/quack_bet/quack_banco.py`), e a temporada de cada jogo é o ano de `partida_data`. Um ano sem entrada usa a regra mais recente.

| Fração de acertadores | 2026 | 2027 |
|---|---|---|
| até 25% | 200 | 250 |
| até 50% | 150 | 200 |
| até 75% | 100 | 150 |
| acima de 75% | 50 | 100 |

O limite entra na faixa mais rara, e se ninguém acertou ninguém pontua. Decisões e simulações em `docs/planejamento_brasileirao_2027.md`.

## Banco de dados

SQLite em `data/` na raiz do projeto (ignorado pelo git via `*.db`). Todos os caminhos ficam em `src/utils/bancos.py`, usado pelo bot e pelo site; as pastas são criadas na inicialização (`main.py`).

Os bancos do Quack Bet ficam em `data/quack_bet/`, um por ano e competição, no padrão `quack_bet_{ano}_{competicao}[_{sufixo}].db`:
- `quack_bet_2027_br.db` — tabelas `usuarios`, `jogos`, `palpites` (Brasileirão ativo, `bancos.TEMPORADA_QUACK_BET`; criado vazio pelo bot no start). `quack_bet_2026_br.db` é a temporada anterior, lida só pelo site.
- `quack_bet_2026_br_tierlist.db` (**congelado**, só leitura) e `quack_bet_2027_br_tierlist.db` (ativo, `bancos.TEMPORADA_TIERLIST`) — tierlist, um banco por ano.
- `quack_bet_2026_copa.db` — Copa do Mundo (encerrada; o bot não grava registros nele).
- Fora de `data/quack_bet/`: `data/guess/game_guess.db` e `data/aniversario/aniversario_bobo.db`.
- O registro de resultado grava junto nos bancos dos palpites e da tierlist: os dois precisam existir, em `journal_mode` `delete`, e ser copiados e restaurados **juntos**.
- `quack_bet.db` (sem uso) fica na raiz.
- `data/quack_bet/quack_bet_2027_br_palpites_apagados.jsonl` — cópia dos jogos adiados apagados (não é banco; fora do git). Não sobrescrever no deploy e incluir no backup.

Na inicialização, `bancos.avisar_bancos_fora_de_data()` imprime `[bancos] AVISO` no log se encontra um banco com nome ou local antigo (raiz, `data/copa/`, `data/tierlist/` etc.; o bot usaria um banco novo e vazio) ou nos dois lugares. Em produção, a migração é manual: parar o bot, fazer backup, mover/renomear os `.db` com o nome exato, enviar o código sem `data/` nem `*.db` e só então subir. Roteiro em `.claude/rules/arquitetura.md`.

Padrão de acesso: `conn, cursor = get_db_connection()` → SQL cru com parâmetros `?` → `commit()` / `close()`. O schema é criado no `__init__` do Cog (`CREATE TABLE IF NOT EXISTS`). Não há migrations — alterar colunas exige cuidado com o banco de produção existente (`jogos.rodada` é criada no start por `ALTER TABLE`, se faltar).

## Convenções e cuidados

- Horários usam `ZoneInfo("America/Sao_Paulo")`; `partida_data` é string `YYYY-MM-DD HH:MM:SS` comparada lexicograficamente.
- O bot assume um único servidor (`bot.guilds[0]`).
- Clubes (Quack Bet, tierlist, projeção e site): use `src/utils/clubes_br.py` sempre com a temporada do jogo, `get_clube(id, temporada)`, `nome_clube` ou `titulo_confronto` (2026 = IDs do Cartola, 2027 = IDs da ESPN). `src/quack_bet/times.py` é uma lista antiga.
- **Tierlist/projeção (2027):** jogos sincronizados pela ESPN (`src/quack_tierlist/endpoints_espn.py`); a temporada ativa é `bancos.TEMPORADA_TIERLIST`, e a de 2026 está congelada (banco só leitura). O site mostra Brasileirão 27 (sem prefixo) e 26 (`/2026`) pelo seletor do header. Na virada de temporada, trocar à mão e juntos `TEMPORADA_TIERLIST` e `TEMPORADA_QUACK_BET` (em `src/utils/bancos.py`), `TEMPORADAS_BRASILEIRAO` e `COMPETICOES` (site), cadastrar as rodadas do ano (`RODADAS_POR_TEMPORADA`), e fechar antes qualquer votação da tierlist aberta. Se não combinarem, o site imprime `[temporadas] AVISO` ao iniciar. Roteiro em `docs/planejamento_brasileirao_2027.md`. Detalhes em `.claude/rules/quack_tierlist.md` e `site.md`.
- **Placar na projeção:** em jogo com status 1, 2 ou 3 no Quack Bet, só o registro de resultado grava o placar; nos demais, a sincronização da tierlist segue a ESPN.
- **Voto de cada pessoa (2027 em diante):** a página "Votos" (`/projecao/votos`) e `/tierlist pessoa` mostram os votos das votações fechadas com marcas de acerto. A regra é única para bot e site (`src/quack_tierlist/marcas.py`) e é calculada na leitura, sem gravar. No site, o modal de cada time da tierlist (`/projecao` e página do time) também lista quem votou em cada tier na última votação fechada, sem as marcas; esse dado não vai para a API (só `/api/ranking?tipo=tierlist` traz nome e ID de quem votou, sem o tier dado a cada time).
- **Ranking da Tierlist (2027 em diante):** acertos de tier somados por ciclo de votação, no `/ranking_quack_bet`, em `/?tipo=tierlist` e na API. Cálculo único para bot e site (`src/quack_tierlist/ranking_consulta.py`), na leitura, sem gravar. A temporada só encerra (e soma o início x fim) com os jogos finalizados ou arquivados no Quack Bet, e com placar na projeção em todos os finalizados. Regras em `.claude/rules/quack_tierlist.md`.
- Há IDs de emojis e cargos fixos no código (ex.: emoji `<:brasileirao:...>`, cargo `quack mod`).
- Embeds usam `get_sort_triples_color()` para a cor.
- Comandos de admin (catalogar, listar, tierlist) não têm checagem de permissão no código. As exceções são `/registrar_resultado`, `/arquivar_jogo` e o temporário `/sincronizar_rodadas`, restritos ao cargo `quack mod`.
