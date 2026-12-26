# O /ranking_copa mostra "Página 1/0" quando não há usuários
- Tipo: bug
- Gravidade: baixa
- Origem: remoção dos comandos da Copa (issue #44), 26/12/2026
- Onde: `commands/quack_bet_copa.py`, `RankingCopaView.gerar_embed`

**O que acontece:** com o ranking vazio, o embed sai sem descrição e com o rodapé "Página 1/0", porque o total de páginas é calculado como `(0 - 1) // 15 + 1 = 0`.

**Quando acontece:** só com a tabela `usuarios` da Copa vazia, por exemplo se o banco sumir e for recriado. A cópia local tinha 45 usuários na execução de origem.

**Impacto:** quem usar o comando nessa situação vê uma resposta confusa, sem explicação.

**Sugestão:** responder com uma mensagem como "Nenhum jogador no ranking" quando a lista vier vazia.
