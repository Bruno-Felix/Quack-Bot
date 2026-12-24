# Alguns documentos descrevem coisas que não existem mais
- Tipo: documentação
- Gravidade: baixa
- Origem: bancos por ano, 22/12/2026, e template de task, 23/12/2026
- Onde: `README.md`, "Funcionalidades"; `docs/planejamento_brasileirao_2027.md`, "Virada de temporada", "Jogos pendentes de 2026" e "Seletor de temporada no site"; `.claude/rules/site.md`, "Pontos de atenção"

**O que acontece:** O README cita `/hoje`, `/semana` e `!fifa`, que não estão no código, e não cita o Quack Bet. O planejamento diz que o site mostrará só 2027 e trata o seletor de temporada como ideia, mas ele já existe. Também diz que os 11 jogos pendentes de 2026 ainda não foram arquivados em produção, mas a cópia do banco de produção de 22/12/2026 já traz os 11 com status 4. Em `site.md`, a numeração dos pontos está fora de ordem.

**Quando acontece:** Ao consultar esses documentos.

**Impacto:** Pessoas e agentes podem partir de informação errada.

**Sugestão:** Uma task só de docs para corrigir os três.
