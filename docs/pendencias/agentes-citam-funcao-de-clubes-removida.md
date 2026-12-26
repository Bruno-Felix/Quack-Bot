# Agentes da esteira citam `get_clubes_br_por_id`, que não existe mais
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: Quack Bet 2027 (issue #28), 25/12/2026
- Onde: `.claude/agents/dev-bot.md` e `.claude/agents/revisor.md`

**O que acontece:** As instruções mandam usar `get_clubes_br_por_id`, removida na issue #28.

**Quando acontece:** Nas execuções da esteira que usam o `dev-bot` ou o `revisor`.

**Impacto:** Orientação errada para os agentes.

**Sugestão:** Citar `get_clube(id, temporada)`, de `src/utils/clubes_br.py`. Como é parte da esteira, a mudança é feita fora da `/nova-feature`.
