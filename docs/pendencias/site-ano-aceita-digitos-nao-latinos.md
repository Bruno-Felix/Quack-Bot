# O ano na URL do site aceita dígitos não latinos
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #35, 25/12/2026
- Onde: `src/site/rotas.py`, rotas `/{temporada:\d{4}}` e `/api/{temporada:\d{4}}` (`criar_app`) e `get_temporada`

**O que acontece:** `/٢٠٢٦/jogos` (2026 em dígitos arábicos) responde 200 com a página de 2026. Já acontecia antes da issue #35.

**Quando acontece:** Quando o ano é escrito com outros dígitos Unicode, que `\d` e `int()` aceitam.

**Impacto:** Praticamente nenhum. Só cria um endereço alternativo para a mesma página. Em URL inexistente, como `/٢٠٢٦/x`, o menu cai no Brasileirão 27, porque `contexto_da_url` compara o ano como texto.

**Sugestão:** Usar `[0-9]{4}` no padrão das rotas.
