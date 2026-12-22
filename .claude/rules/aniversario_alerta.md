---
paths:
    - 'commands/aniversario_alerta.py'
    - 'src/aniversario_bobo/aniversario_banco.py'
    - 'src/utils/bancos.py'
    - 'static/aniversario.gif'
---

# Alerta de Aniversário

**Arquivo:** `commands/aniversario_alerta.py` — Cog `AniversarioAlerta`
**Dados:** `data/aniversario/aniversario_bobo.db` (ver [aniversario_bobo.md](aniversario_bobo.md))
**Variável:** `QUACK_BOT_BIRTHDAY_CHANNEL_ID`
**Arquivo estático:** `static/aniversario.gif`

Tarefa diária que parabeniza os aniversariantes do dia. Não tem comandos.

## Agendamento

- `discord.ext.tasks.loop(time=10:00, tzinfo=UTC-3)`, iniciado no `__init__` do Cog. O fuso UTC-3 é fixo (`timezone(timedelta(hours=-3))`), não `ZoneInfo`.
- `before_loop` espera `bot.wait_until_ready()`.
- `cog_unload` cancela o loop.
- O horário fica nas constantes `hour = 10` e `minute = 0`, no topo do arquivo.

## Fluxo (`check_aniversarios`)

0. No `__init__`, `QUACK_BOT_BIRTHDAY_CHANNEL_ID` é convertido para `int`. Se estiver ausente ou não for numérico, fica `None`.
1. Se o ID do canal é `None` → log "Canal de aniversário não configurado." e encerra.
2. `listar_aniversarios()` devolve todos os pares `(id, 'dd/mm')`.
3. `bot.get_channel(canal_id)`. Se o canal não for encontrado → log e encerra.
4. `today_str = date.today().strftime("%d/%m")`, no horário local do servidor.
5. Filtra os registros com `date == today_str`, uma comparação **exata de texto**.
6. Para cada aniversariante encontrado no cache (`bot.get_user`), monta a menção. Quem não está no cache é ignorado.
7. Envia o embed dourado "🎉 Aniversariantes do dia! 🎂" ("Hoje é aniversário de @a, @b! Parabéns! 🎂"), com o GIF `static/aniversario.gif` em anexo.
8. Sem aniversariantes → apenas log.

## Pontos de atenção

- `date.today()` usa o fuso do servidor, não UTC-3. Às 10:00 de Brasília (13:00 UTC) a data só diverge se o servidor estiver em UTC+11 ou mais, então na prática bate.
- Datas cadastradas sem zero à esquerda (`5/3`) nunca casam com `05/03`.
- Se todos os aniversariantes estiverem fora do cache, o embed sai com a lista de menções vazia.
- A variável `now` é calculada e não é usada.
