# Alguns documentos descrevem coisas que não existem mais
- Tipo: documentação
- Gravidade: baixa
- Origem: bancos por ano, 22/12/2026, template de task, 23/12/2026, e emojis dos promovidos (issue #30), 25/12/2026
- Onde: `README.md`, "Funcionalidades"; `docs/planejamento_brasileirao_2027.md`, "Virada de temporada", "Jogos pendentes de 2026" e "Seletor de temporada no site"; `.claude/rules/site.md`, "Pontos de atenção"; `.claude/rules/arquitetura.md`, tabela de "IDs fixos", linha do emoji `<:brasileirao:...>`

**O que acontece:** O README cita `/hoje`, `/semana` e `!fifa`, que não estão no código, e não cita o Quack Bet. O planejamento diz que o site mostrará só 2027 e trata o seletor de temporada como ideia, mas ele já existe. Também diz que os 11 jogos pendentes de 2026 ainda não foram arquivados em produção, mas a cópia do banco de produção de 22/12/2026 já traz os 11 com status 4. Em `site.md`, a numeração dos pontos está fora de ordem. Em `arquitetura.md`, a linha do emoji `<:brasileirao:...>` lista só `quack_bet.py` e `quack_bet_aposta.py`, mas `commands/quack_tierlist.py` também o usa, na constante `EMOJI_BRASILEIRAO`.

**Quando acontece:** Ao consultar esses documentos, por exemplo a tabela de IDs fixos para trocar o emoji.

**Impacto:** Pessoas e agentes podem partir de informação errada. Quem trocar o emoji seguindo o `arquitetura.md` pode esquecer os títulos da tierlist.

**Sugestão:** Uma task só de docs para corrigir os quatro, acrescentando `quack_tierlist.py` à linha do emoji.
