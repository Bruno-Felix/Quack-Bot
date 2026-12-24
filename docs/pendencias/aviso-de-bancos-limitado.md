# O aviso de bancos fora do lugar só serve para a migração de 2026
- Tipo: melhoria
- Gravidade: baixa
- Origem: bancos em `data/` e bancos por ano, 22/12/2026
- Onde: `src/utils/bancos.py`, `_bancos_esperados` e `avisar_bancos_fora_de_data`

**O que acontece:** Os nomes procurados para a Copa e a tierlist têm o ano 2026 fixo. O `print` também não força a saída imediata, então o aviso pode aparecer com atraso no log.

**Quando acontece:** Em migrações futuras ou ao acompanhar o log logo após o deploy.

**Impacto:** Um banco no lugar errado pode passar despercebido.

**Sugestão:** Depois da migração em produção, avaliar se o aviso ainda é necessário. Se for, usar `flush=True`.
