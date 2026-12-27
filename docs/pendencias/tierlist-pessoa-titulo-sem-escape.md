# O nome da pessoa entra sem escape no título do embed de `/tierlist pessoa`
- Tipo: bug
- Gravidade: baixa
- Origem: issue #48, 27/12/2026
- Onde: `commands/quack_tierlist.py`, `embed_marcas`

**O que acontece:** O título usa `display_name` sem `escape_markdown`, enquanto o aviso de quem não votou usa.

**Quando acontece:** Quando o nome tem `*` ou `_`. Identificado pela leitura do código, sem conferir no Discord.

**Impacto:** Só aparência: o nome pode sair formatado.

**Sugestão:** Usar `discord.utils.escape_markdown` também no título.
