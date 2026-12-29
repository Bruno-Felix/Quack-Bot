# Alguns documentos descrevem coisas que não existem mais
- Tipo: documentação
- Gravidade: baixa
- Origem: bancos por ano, 22/12/2026, template de task, 23/12/2026, emojis dos promovidos (issue #30), 25/12/2026, e remoção do comando temporário de rodadas (issue #64), 29/12/2026
- Onde: `docs/planejamento_brasileirao_2027.md`, "Virada de temporada", "Jogos pendentes de 2026", "Seletor de temporada no site" e o "Roteiro de deploy" de "Jogos adiados (issue #29)"; `.claude/rules/site.md`, "Pontos de atenção"; `.claude/rules/arquitetura.md`, tabela de "IDs fixos", linha do emoji `<:brasileirao:...>`

**O que acontece:** O planejamento trata o seletor de temporada como ideia, mas ele já existe. Também diz que os 11 jogos pendentes de 2026 ainda não foram arquivados em produção, mas a cópia do banco de produção de 22/12/2026 já traz os 11 com status 4. Ainda no planejamento, a virada para 2027 aparece como não publicada ("Código pronto (issue #28): `TEMPORADA_QUACK_BET = 2027`, falta o deploy"), e os roteiros da virada e da #29 aparecem como passos a fazer. O usuário confirmou que as #56 e #60, feitas sobre esse código, já estão em produção; por isso a virada e a #29 também devem ter subido, o que não foi confirmado diretamente. Em `site.md`, a numeração dos pontos está fora de ordem. Em `arquitetura.md`, a linha do emoji `<:brasileirao:...>` lista só `quack_bet.py` e `quack_bet_aposta.py`, mas `commands/quack_tierlist.py` também o usa, na constante `EMOJI_BRASILEIRAO`.

**Quando acontece:** Ao consultar esses documentos, por exemplo a tabela de IDs fixos para trocar o emoji, ou o planejamento para saber o que falta publicar.

**Impacto:** Pessoas e agentes podem partir de informação errada. Quem trocar o emoji seguindo o `arquitetura.md` pode esquecer os títulos da tierlist. Quem seguir o roteiro da virada vai encontrar um passo vencido, que manda confirmar que `quack_bet_2027_br.db` ainda não existe em produção, onde ele já existe com os jogos de 2027.

**Sugestão:** Uma task só de docs para corrigir esses pontos, acrescentando `quack_tierlist.py` à linha do emoji. Nos roteiros da virada e da #29, confirmar com o usuário, marcar como concluídos e manter os avisos de backup e o caminho de volta.
