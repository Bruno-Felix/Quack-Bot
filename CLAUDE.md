# Quack Bot - Bobeira

Bot de Discord (discord.py) usado no servidor Bobeira. A principal funcionalidade é o **Quack Bet**: palpites de vitória/empate/derrota nos jogos do Brasileirão. Há também Quack Bet da Copa, Cartola, aniversários, guess de idols de K-pop, lançamentos de música e correção de links sociais.

Código, mensagens, comandos e commits são em **português**.

## Commits

**Nunca adicione o Claude como `Co-Authored-By` no commit**, nem outra assinatura do Claude em commits ou pull requests.

## Regra de trabalho

**Sempre crie um plano antes de implementar.** Antes de alterar qualquer código, apresente um plano (arquivos afetados, mudanças propostas, impacto no banco/comandos) e aguarde aprovação. Só implemente depois do OK.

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
- `src/` — lógica e acesso a dados, separados por feature (`quack_bet/`, `quack_bet_copa/`, `cartola/`, `guess/`, ...).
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

Status do jogo: `0=Cadastrado, 1=Postado, 2=Palpites encerrados, 3=Finalizado`.

Pontuação: quem acerta ganha `total_de_palpites / palpites_no_resultado_certo` (arredondado em 2 casas) e +1 acerto. Ou seja, palpites menos populares valem mais.

## Banco de dados

SQLite, um arquivo por feature, criado no diretório de trabalho (ignorados pelo git via `*.db`):
- `quack_bet_br_2026.db` — tabelas `usuarios`, `jogos`, `palpites` (um banco por temporada; nome em `quack_banco.QUACK_BET_DB`)
- `quack_bet_copa.db`, `game_guess.db`, banco de aniversários

Padrão de acesso: `conn, cursor = get_db_connection()` → SQL cru com parâmetros `?` → `commit()` / `close()`. O schema é criado no `__init__` do Cog (`CREATE TABLE IF NOT EXISTS`). Não há migrations — alterar colunas exige cuidado com o banco de produção existente.

## Convenções e cuidados

- Horários usam `ZoneInfo("America/Sao_Paulo")`; `partida_data` é string `YYYY-MM-DD HH:MM:SS` comparada lexicograficamente.
- O bot assume um único servidor (`bot.guilds[0]`).
- Clubes: use `get_clubes_br_por_id` (lê `src/data/times_br.json`). `src/quack_bet/times.py` é uma lista antiga.
- Há IDs de canais/emojis fixos no código (ex.: canal em `processar_palpites`, emoji `<:brasileirao:...>`).
- Embeds usam `get_sort_triples_color()` para a cor.
- Comandos de admin (catalogar, registrar resultado, listar) não têm checagem de permissão no código.
