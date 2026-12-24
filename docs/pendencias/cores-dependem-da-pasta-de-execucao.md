# As cores dos embeds dependem da pasta de onde o bot é iniciado
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: bancos em `data/`, 22/12/2026
- Onde: `src/utils/triples_colors.py`, `JSON_PATH`

**O que acontece:** O JSON é lido por caminho relativo. Se não for encontrado, o código usa uma lista fixa sem avisar.

**Quando acontece:** Ao rodar o bot ou um teste a partir de outra pasta.

**Impacto:** Só visual: as cores sorteadas vêm da lista fixa.

**Sugestão:** Montar o caminho a partir do próprio arquivo, como nos outros módulos.
