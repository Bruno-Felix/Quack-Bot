---
paths:
    - 'commands/music.py'
    - 'src/music/calendar.py'
    - 'src/music/endpoints_music.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Calendário de K-pop

**Arquivo:** `commands/music.py` — Cog `Music`
**Lógica:** `src/music/calendar.py`, `src/music/endpoints_music.py`
**Variável:** `QUACK_BOT_CHANNEL_ID` (neste Cog, só a rotina desativada a usa; a mesma variável é o canal do Quack Bet e da tierlist, ver [arquitetura.md](arquitetura.md#variáveis-de-ambiente))
**Banco:** nenhum

Lista os lançamentos (comebacks) de K-pop do mês por scraping do kpopofficial.

## `/calendario_kpop`

**Parâmetros:** nenhum. **Resposta:** pública.

1. `calendar.get_month_kpop_calendar()`:
   - pega o mês atual com `datetime.now()`, no fuso do servidor;
   - converte com `calendar.month_name[mes].lower()` (inglês: `november`);
   - chama `request_month_kpop_calendar(mes, ano)`.
2. Embed "Lançamentos!! — Todos os lançamentos do Mes", com o autor (nome e avatar de quem chamou).
3. Um campo por lançamento:
   ```
   📅 **{month} {date}**
   🎤 **{title}**
   💿 {views}
   ⏰ {album}
   ```
4. Sem resultados → campo "🚫 **Sem lançamentos!**".

## Origem dos dados — scraping

`request_month_kpop_calendar(month, year)`:

1. `GET https://kpopofficial.com/kpop-comeback-schedule-{month}-{year}/` com `User-Agent: Mozilla/5.0` (`requests`, síncrono).
2. `raise_for_status()`.
3. Procura `ul.wp-block-post-template`. Se não encontrar → `Exception("Lista de comebacks não encontrada")`.
4. Para cada `li`, lê os textos de `.gspb_meta_value`:
   - menos de 4 valores → o item é ignorado;
   - mapeamento: `[0] month`, `[1] date`, `[2] title`, `[3] album`, `[4] views` (opcional, `None` se faltar).

## `hoje_diario()` — rotina desativada

Postaria os lançamentos do dia no canal `QUACK_BOT_CHANNEL_ID`. **Não está agendada** e chama `calendar.get_daily_kpop_calendar`, que **não existe**. Se for chamada, falha com `AttributeError`.

## Pontos de atenção

- **Limite de 25 campos por embed:** meses com mais de 25 comebacks fazem o envio falhar.
- **Rótulos possivelmente trocados:** `💿` mostra `views` e `⏰` mostra `album`. Os nomes das chaves seguem a ordem do HTML e podem não refletir o conteúdo real.
- Erros de rede ou de HTML não são tratados, e a interação fica "pensando".
- O `requests` síncrono bloqueia o event loop.
