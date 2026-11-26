---
paths:
    - 'commands/aniversario_idol.py'
    - 'src/aniversario_idol/idols_birthday.py'
    - 'src/aniversario_idol/endpoints_idols_birthday.py'
    - 'src/utils/paginator.py'
---

# Aniversário de Idols

**Arquivo:** `commands/aniversario_idol.py` — Cog `AniversarioIdol`
**Lógica:** `src/aniversario_idol/idols_birthday.py`, `src/aniversario_idol/endpoints_idols_birthday.py`
**Banco:** nenhum

Consulta os aniversários de idols de K-pop por scraping do site kpopping.

## `/aniversario_idol [data] [dia_especifico]`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `data` | `Literal["Hoje"]` opcional | dia atual |
| `dia_especifico` | str opcional | `dd/mm` |

**Resposta:** pública.

1. `data == "Hoje"` → usa `date.today()`, que segue o fuso do servidor.
2. Senão, se veio `dia_especifico`:
   - valida com `strptime("%d/%m")`. Inválido → "Data inválida ou formato incorreto. Use dd/mm (Ex: 25/12).";
   - separa o dia e o mês.
3. Sem nenhum parâmetro → "Por favor, selecione 'Hoje' ou digite uma data específica."
4. Converte o mês para o **nome por extenso em minúsculas**, com `strftime("%B").lower()` (ex.: `december`).
5. Chama `aniversario_scraping(dia, mes)`.
6. Embed verde (`0xccff66`) com o título "Aniversariantes de hoje!" ou "Aniversariantes de {dia}/{mes}!" e um único campo "Parabéns!" com o resultado.

## Origem dos dados — scraping

`get_page_content(mes, dia)`:

- `GET https://kpopping.com/categories/birthday/month/{mes}?day={dia}` (via `aiohttp`).
- HTTP ≠ 200 → `Exception("Erro ao buscar os dados.")`.

`aniversario_scraping(dia, mes)` faz o parse com BeautifulSoup:

1. Percorre as linhas `tbody tr` e ignora as que têm menos de 3 `<td>`.
2. Extrai os campos:
   - `td[0] a` → nome do idol (linhas sem link são ignoradas);
   - `td[1]` → grupo (vazio ou `-` vira `-`);
   - `td[2]` → data no formato `%b %d, %Y` (ex.: `Dec 25, 1995`). Formato inválido → a linha é ignorada.
3. Filtra pelo dia pedido, com dois dígitos.
4. Monta o texto: cabeçalho `dd/mes` seguido de uma linha `**Idol** - Grupo - Mon DD, YYYY` por aniversariante. Sem dia definido, o texto é agrupado por dia (`**-- dd/mes --**`).
5. Nada encontrado → "Nenhum aniversário encontrado."

## Pontos de atenção

- **Limite de 1024 caracteres** por campo de embed: dias com muitos aniversariantes fazem o envio falhar. O paginador (`split_text_by_newline`, `send_paginated_embeds`) é importado, mas não é usado.
- `strftime("%B")` depende do **locale** do servidor. Em um locale pt-BR, o mês vira `dezembro` e a URL do site quebra.
- Erros de HTTP ou de parse não são tratados, e a interação fica "pensando".
- Mudanças no HTML do kpopping quebram o scraping silenciosamente (o resultado passa a ser sempre "Nenhum aniversário encontrado.").
- O título mostra o mês em inglês (`25/december`).
