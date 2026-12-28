# O critério de desempate da tierlist está repetido no site
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/consultas_projecao.py`, `achar_empate`; `src/quack_tierlist/projecao.py`, `calcular_consenso`; `src/site/templates/_votos_time.html`, texto da regra

**O que acontece:** Para explicar o empate de média, o site refaz a comparação "mais votos nos tiers melhores, depois o nome". A regra também está escrita no modal.

**Quando acontece:** Ao mudar o critério em `calcular_consenso` sem mudar o site.

**Impacto:** O texto da regra fica desatualizado. A frase do empate some quando a ordem gravada contradiz o critério antigo, ou pode dar o motivo errado quando coincide com ele.

**Sugestão:** Se o critério mudar, extrair a chave de ordenação para uma função em `projecao.py` e usá-la nos dois lugares.
