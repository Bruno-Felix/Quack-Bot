# O site demora até 1 minuto para mostrar dados novos
- Tipo: melhoria
- Gravidade: baixa
- Origem: times de 2027, 22/12/2026
- Onde: `src/site/protecao.py`, `Cache`; `src/site/rotas.py`

**O que acontece:** O cache não é limpo quando o bot grava resultados ou sincroniza jogos; ele só expira pelo tempo (`SITE_CACHE_SECONDS`, padrão 60).

**Quando acontece:** Logo após registrar um resultado ou sincronizar.

**Impacto:** Por até um minuto o site mostra dados antigos.

**Sugestão:** Provavelmente aceitável. Se incomodar, limpar o cache após as gravações.
