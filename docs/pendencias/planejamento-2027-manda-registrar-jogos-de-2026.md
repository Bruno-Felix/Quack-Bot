# O planejamento de 2027 ainda fala em registrar quatro jogos de 2026
- Tipo: documentação
- Gravidade: baixa
- Origem: issue #56, 28/12/2026 (o texto é anterior a ela)
- Onde: `docs/planejamento_brasileirao_2027.md`, seção "Jogos pendentes de 2026"

**O que acontece:** A seção diz, sobre 4 jogos de 29/07/2026, "Quando registrados, pagam pela regra de 2026" e "Registrar ou descartar antes de fechar a temporada". O bot só registra resultados na temporada ativa (2027), como o próprio documento diz no roteiro de deploy da virada. A seção também diz que o arquivamento dos 11 jogos pendentes ainda não foi executado em produção, mas o roteiro espera 11 jogos com status 4 nos totais de 2026. Não foi confirmado o que está no banco de produção.

**Quando acontece:** Ao ler a seção.

**Impacto:** Alguém pode tentar registrar um jogo de 2026 pelo comando e não conseguir.

**Sugestão:** Reescrever a seção com o que foi feito com esses jogos, depois de confirmar em produção.
