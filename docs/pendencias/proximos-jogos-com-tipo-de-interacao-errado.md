# `/proximos_jogos` anota a interação como `discord.Integration`
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: #39, 26/12/2026
- Onde: `commands/quack_bet.py`, assinatura de `proximos_jogos`

**O que acontece:** o parâmetro `interaction` está anotado como `discord.Integration`, mas o tipo correto é `discord.Interaction`.

**Quando acontece:** na análise estática, em que o `pyright` acusa 3 erros nesse comando. Sem sinal de efeito na execução.

**Impacto:** quem desenvolve fica sem checagem de tipo e autocompletar corretos nesse comando, e os erros podem esconder avisos reais.

**Sugestão:** trocar a anotação para `discord.Interaction`.
