# Usuário apagado do Discord derruba o `/ranking_quack_bet` em Acertos e Pontos
- Tipo: bug
- Gravidade: média
- Origem: #55, 29/12/2026
- Onde: `commands/quack_bet.py`, `ranking_quack_bet`

**O que acontece:** o comando chama `bot.fetch_user` para cada pessoa, uma por vez e sem tratar erro. A opção Tierlist não faz isso: usa só os membros em memória (`nome_membro`), com "Usuário desconhecido" para quem não está no servidor.

**Quando acontece:** em Acertos ou Pontos, se alguém do ranking não existir mais ou se o Discord falhar na busca. Visto no código, sem reproduzir.

**Impacto:** ninguém recebe o ranking, e com muitos jogadores a resposta fica lenta.

**Sugestão:** usar o `nome_membro` também em Acertos e Pontos, ou só chamar `fetch_user` para quem não estiver em memória, com um nome genérico em caso de falha.
