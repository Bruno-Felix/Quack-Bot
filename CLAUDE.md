# Quack Bot - Bobeira

Bot de Discord (discord.py) usado no servidor Bobeira. A principal funcionalidade é o **Quack Bet**: palpites de vitória/empate/derrota nos jogos do Brasileirão. Há também Quack Bet da Copa, tierlist dos times com projeção de pontos, site de visualização do Quack Bet, Cartola, aniversários, guess de idols de K-pop, lançamentos de música e correção de links sociais.

Código, mensagens, comandos e commits são em **português**.

## Commits

**Nunca adicione o Claude como `Co-Authored-By` no commit**, nem outra assinatura do Claude em commits ou pull requests.

## Regra de trabalho

**Sempre crie um plano antes de implementar.** Antes de alterar qualquer código, apresente um plano (arquivos afetados, mudanças propostas, impacto no banco/comandos) e aguarde aprovação. Só implemente depois do OK.

## Esteira de desenvolvimento

Features e correções passam pela esteira **`/nova-feature <pedido>`** (skill em `.claude/skills/nova-feature/`). A conversa principal orquestra subagentes de `.claude/agents/` em sequência:

`planejador` → `guardiao-dados` → ⛔ plano → `designer-site` (3 opções em artefatos, só se mudar o site) → ⛔ design → `dev-bot` → `dev-site` → `guardiao-dados` (diff) → `analista-qualidade` → ⛔ sugestões → `testador` → `documentador` → `revisor`

- A aprovação do plano na esteira cumpre a regra de trabalho acima.
- Cada etapa faz **só o que foi pedido**. Problemas encontrados fora do pedido vão para a seção "Fora do escopo" e são mostrados ao usuário, sem correção.
- Cada execução fica registrada em `.claude/esteira/execucoes/`.
- **Guardião de dados:** o hook `.claude/hooks/guardiao_dados.py` (em `.claude/settings.json`) vale para toda sessão. Ele bloqueia escrita direta em `.db` e pede confirmação antes de mudar schema, nome de banco, `FAIXAS_POR_TEMPORADA` ou `DELETE`, e antes de apagar, mover ou sobrescrever bancos. Não tente contorná-lo.
- **Documentação** (`CLAUDE.md`, `README.md`, `.claude/rules/`, `docs/`) é responsabilidade do agente `documentador`.
- Regras de qualidade de código: skill `padrao-qualidade-quack`.
- Detalhes em `.claude/rules/README.md`.

## Rodando

```
pip install -r requirements.txt
python main.py
```

- Variáveis em `.env` (ver `.env.example`). Principal: `DISCORD_TOKEN`, `ESPORTES_CHANNEL_ID`.
- Deploy na Square Cloud (`squarecloud.config`, `MAIN=main.py`).
- Não há testes automatizados.

## Estrutura

- `main.py` — cria o bot, carrega **todo** `.py` em `commands/` como extensão, sincroniza slash commands e inicia o scheduler.
- `commands/` — Cogs (cada arquivo tem `async def setup(bot)`). Comandos são `app_commands` (slash).
- `src/` — lógica e acesso a dados, separados por feature (`quack_bet/`, `quack_bet_copa/`, `quack_tierlist/`, `cartola/`, `guess/`, ...).
- `src/site/` — site de visualização do Quack Bet (aiohttp + Jinja2), servido dentro do processo do bot pelo Cog `commands/site.py`, lendo os bancos em modo somente leitura.
- `src/schedule.py` — tarefas periódicas com a lib `schedule`, chamando métodos de Cogs via `bot.get_cog("NomeDoCog")`.
- `src/data/` — JSONs estáticos (ex.: `times_br.json` com clubes, nomes e emojis).
- `static/` — imagens, fontes e JSONs da Copa.

## Quack Bet (Brasileirão)

Arquivos: `commands/quack_bet.py`, `commands/quack_bet_aposta.py`, `src/quack_bet/quack_banco.py`, `src/quack_bet/endpoints_get_jogos.py`.

Fluxo:
1. **Catalogar** — jogos vêm da API do Cartola (`https://api.cartola.globo.com/partidas`) e são inseridos na tabela `jogos` (status 0).
2. **Postar** — cada jogo vira um embed no canal de esportes com as reações `1️⃣` (casa), `🇪` (empate), `2️⃣` (visitante). O `message_id` é salvo no jogo.
3. **Fechar palpites** — a cada :00 e :30, jogos cuja `partida_data` já passou têm as reações lidas; cada reação vira uma linha em `palpites` e o jogo vai para status 2.
4. **Registrar resultado** — `/registrar_resultado partida_id resultado(1|E|2)` muda para status 3 e pontua.

Status do jogo: `0=Cadastrado, 1=Postado, 2=Palpites encerrados, 3=Finalizado, 4=Arquivado`.

**Arquivado (4):** jogo sem resultado encerrado de vez (ex.: adiado e nunca remarcado), via `/arquivar_jogo partida_id` (só cargo `quack mod`). Sai do fechamento de palpites, da postagem e do registro de resultado; os palpites ficam guardados e ninguém pontua. Não há comando para desarquivar.

Pontuação por **faixas de raridade**: quem acerta ganha pontos conforme a fração dos palpites do jogo que acertou o resultado, e +1 acerto. As faixas ficam em `FAIXAS_POR_TEMPORADA` (`src/quack_bet/quack_banco.py`), e a temporada de cada jogo é o ano de `partida_data`. Um ano sem entrada usa a regra mais recente.

| Fração de acertadores | 2026 | 2027 |
|---|---|---|
| até 25% | 200 | 250 |
| até 50% | 150 | 200 |
| até 75% | 100 | 150 |
| acima de 75% | 50 | 100 |

O limite entra na faixa mais rara, e se ninguém acertou ninguém pontua. Decisões e simulações em `docs/planejamento_brasileirao_2027.md`.

## Banco de dados

SQLite, um arquivo por feature, criado no diretório de trabalho (ignorados pelo git via `*.db`):
- `quack_bet_br_2026.db` — tabelas `usuarios`, `jogos`, `palpites` (um banco por temporada; nome em `quack_banco.QUACK_BET_DB`)
- `quack_bet_copa.db`, `quack_tierlist.db`, `game_guess.db`, banco de aniversários

Padrão de acesso: `conn, cursor = get_db_connection()` → SQL cru com parâmetros `?` → `commit()` / `close()`. O schema é criado no `__init__` do Cog (`CREATE TABLE IF NOT EXISTS`). Não há migrations — alterar colunas exige cuidado com o banco de produção existente.

## Convenções e cuidados

- Horários usam `ZoneInfo("America/Sao_Paulo")`; `partida_data` é string `YYYY-MM-DD HH:MM:SS` comparada lexicograficamente.
- O bot assume um único servidor (`bot.guilds[0]`).
- Clubes: use `get_clubes_br_por_id` (lê `src/data/times_br.json`). `src/quack_bet/times.py` é uma lista antiga.
- Há IDs de canais/emojis fixos no código (ex.: canal em `processar_palpites`, emoji `<:brasileirao:...>`).
- Embeds usam `get_sort_triples_color()` para a cor.
- Comandos de admin (catalogar, registrar resultado, listar) não têm checagem de permissão no código. A exceção é `/arquivar_jogo`, restrito ao cargo `quack mod`.
