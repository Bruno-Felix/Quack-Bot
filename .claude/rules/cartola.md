---
paths:
    - 'commands/cartola.py'
    - 'src/cartola/cartola.py'
    - 'src/cartola/endpoints_cartola.py'
    - 'src/mentions.py'
    - 'src/schedule.py'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Cartola FC

**Arquivo:** `commands/cartola.py` — Cog `Cartola`
**Lógica:** `src/cartola/cartola.py`, `src/cartola/endpoints_cartola.py`
**Variável:** `ESPORTES_CHANNEL_ID`
**Banco:** nenhum

Informa quando fecha o mercado do Cartola FC e avisa automaticamente no canal de esportes.

## Origem dos dados

`endpoints_cartola.request_market_close_date()`:

- `GET https://api.cartola.globo.com/mercado/status` (síncrono, sem timeout)
- Devolve `rodada_atual` e `fechamento` (objeto com `timestamp` Unix).

`cartola.market_close_date()`:

1. Converte `fechamento.timestamp` em `datetime` no fuso `America/Sao_Paulo`.
2. `diferenca = fechamento - agora`.
3. `status_mercado = diferenca > 0`. O mercado é considerado **aberto se o fechamento está no futuro**, sem usar o campo de status da API.
4. Retorna:
   - `rodada_atual`
   - `fechamento_str` (`dd/mm HH:MM`)
   - `status_mercado` (bool)
   - `diferenca_str` (`"X dias, Y horas e Z minutos"`)
   - `diferenca` (`timedelta`)

---

## `/cartola`

**Parâmetros:** nenhum. **Resposta:** pública.

Embed `Mercado da {rodada}ª rodada` com o autor (nome e avatar de quem chamou):

- `Status:` `Mercado Aberto ✅` ou `Mercado Fechado ❌`
- Se aberto, também `Fechamento:` `dd/mm HH:MM` e `Falta: X dias, Y horas e Z minutos`.

---

## `call_rodada_cartola()` — alerta automático

Roda **a cada hora, em `:00`** (`schedule.py`).

1. Calcula o fechamento.
2. Se o mercado está aberto, calcula `diferenca_horas = total_seconds // 3600` (horas inteiras, arredondadas para baixo).
3. Se `diferenca_horas` é **24** ou **2**, envia no canal `ESPORTES_CHANNEL_ID` o embed "Rodada do Cartola — Não deixe de escalar o Cartola", com o horário de fechamento.

Como o job roda uma vez por hora, cada um dos dois valores acontece uma única vez por rodada. O aviso sai entre 24h e 24h59 antes do fechamento, e de novo entre 2h e 2h59 antes.

## Pontos de atenção

- Erro de rede ou JSON inesperado da API não é tratado. No `/cartola`, a interação fica "pensando". No job, a exceção morre na task.
- `requests` síncrono bloqueia o event loop durante a chamada.
- Com o mercado em manutenção ou a temporada encerrada, o `timestamp` pode estar no passado ou ausente. O comando mostra "Fechado" ou quebra.
- Imports e variáveis sem uso: `get_users_by_reaction`, `CARTOLA_REACTIONS_MESSAGE_ID`.
