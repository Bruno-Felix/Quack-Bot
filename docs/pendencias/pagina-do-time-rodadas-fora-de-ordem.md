# Jogos "a definir" da página do time aparecem com as rodadas fora de ordem
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #60 (PR #61), 28/12/2026
- Onde: `src/quack_tierlist/projecao.py`, `completar_calendario` e `calcular_projecao`; `src/site/consultas_projecao.py`, `get_projecao`; tabela "Jogos" de `src/site/templates/projecao_clube.html` (`/projecao/{clube_id}`)

**O que acontece:** os jogos "a definir" não têm data e ficam no fim da lista, na ordem em que `completar_calendario` os cria (ID do mandante e depois do visitante). A rodada é preenchida depois, pela tabela da CBF, em `get_projecao`, sem reordenar. O template só separa os jogos disputados dos que faltam. A coluna "Rod." pode mostrar uma sequência como 13, 9, 18, 26, 27.

**Quando acontece:** quando a base da tierlist não tem todos os jogos da temporada. Com a temporada toda sincronizada pela ESPN, deve ser raro.

**Impacto:** só visual, para quem consulta a página do time. O plano da #60 decidiu não ordenar por rodada.

**Sugestão:** ordenar os "a definir" por rodada, depois que ela é preenchida.
