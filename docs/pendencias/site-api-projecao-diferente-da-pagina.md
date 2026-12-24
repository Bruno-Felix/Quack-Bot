# Sem jogos, a API da projeção dá 404 e a página responde normalmente
- Tipo: melhoria
- Gravidade: baixa
- Origem: times de 2027, 22/12/2026
- Onde: `src/site/rotas.py`, `api_projecao` e `pagina_projecao`

**O que acontece:** A página mostra um aviso com status 200, e a API devolve 404.

**Quando acontece:** Quando a temporada ainda não tem jogos sincronizados.

**Impacto:** Quem usa a API pode confundir "sem dados" com "endereço errado".

**Sugestão:** Definir um comportamento único ou só documentar a diferença.
