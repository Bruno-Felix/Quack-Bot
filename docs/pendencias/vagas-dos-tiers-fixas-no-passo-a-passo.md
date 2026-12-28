# O passo a passo da pré-temporada tem "3-5-5-5-2" fixo no texto
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #50, 28/12/2026
- Onde: `src/site/templates/projecao.html`, passo "Votar"

**O que acontece:** O texto repete à mão os valores de `TAMANHOS_TIERS`. O modal já usa o global `vagas_tiers`, definido em `src/site/rotas.py`. O passo a passo só aparece sem jogos disputados e sem tierlist fechada.

**Quando acontece:** Ao mudar os tamanhos dos tiers.

**Impacto:** A página informaria uma distribuição errada.

**Sugestão:** Usar `{{ vagas_tiers }}` no passo.
