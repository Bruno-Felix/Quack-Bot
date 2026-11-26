---
paths:
    - 'commands/message.py'
    - 'src/mentions.py'
    - 'static/malu_gowon.gif'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Mensagens — Reações Automáticas

**Arquivo:** `commands/message.py` — Cog `Message`
**Banco:** nenhum

Listener `on_message` que reage ou responde a palavras-chave. Não tem comandos.

## Filtros

A mensagem é ignorada quando:

- o autor é o próprio bot;
- a mensagem tem **embed ou anexo** (incluindo links que geram preview).

Mensagens de outros bots **não** são ignoradas.

## Gatilhos

O texto é comparado em minúsculas (`message.content.lower()`). As regras são independentes, então uma mensagem pode disparar várias.

| Condição | Tipo | Ação |
|---|---|---|
| texto **igual** a `/malu` | igualdade | envia `static/malu_gowon.gif` |
| contém `kaede` | substring | reage `<:kaedeca:1374079658953281536>` |
| texto **igual** a ` fran ` (com espaços) | igualdade | reage `<:sapinhodansa:1377317641760407583>` |
| contém `medica` ou `médica` | substring | reage `<:joia:1374114967418048573>` |
| contém `cafe` ou `café` | substring | reage `<:gatojoia:1374091388010106923>` |
| contém `chuu` | substring | reage `<:chuu:1374091856874307584>` |
| contém `endrick` ou `endrecki` | substring | reage `<:endrecki:1374066506786144387>` |

Os emojis são do servidor Bobeira (IDs fixos). Se um emoji for removido, a reação gera erro no log.

## Pontos de atenção

- **` fran ` praticamente nunca dispara:** o Discord remove espaços nas pontas da mensagem, então a igualdade com espaços não é satisfeita.
- A busca por substring pega palavras maiores, por exemplo `cafeteria`, `medicamento` ou `chuuva`.
- Imports e variáveis sem uso: `get_users_by_reaction`, `randint`, `get_sort_triples_color`, `JOGOS_CHANNEL_ID`, `JOGOS_REACTIONS_MESSAGE_ID`.
