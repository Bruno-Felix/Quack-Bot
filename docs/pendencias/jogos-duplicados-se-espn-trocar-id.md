# Se a ESPN trocar o ID de um jogo, ele fica duplicado na projeção
- Tipo: risco
- Gravidade: média
- Origem: times de 2027, 22/12/2026
- Onde: `src/quack_tierlist/tierlist_banco.py`, `salvar_partidas`

**O que acontece:** A sincronização insere e atualiza jogos pelo ID, mas nunca remove os que sumiram da ESPN. Ela também não ignora os eventos marcados como adiados (`STATUS_POSTPONED`), que `get_partidas_espn` devolve como jogos normais.

**Quando acontece:** Quando a ESPN adia um jogo e cria outro com ID novo, mantendo o antigo como `STATUS_POSTPONED`. Aconteceu em 3 jogos de 2026: Flamengo x Mirassol, Botafogo x Vitória e Bahia x Chapecoense (383 eventos na API para 380 jogos, consulta de 25/12/2026).

**Impacto:** O confronto conta duas vezes na projeção (desde a issue #56, a segunda linha não recebe placar pela sincronização, mas entra como jogo por disputar). O único aviso é o total acima de 380, no `/tierlist_sincronizar`; a sincronização automática não avisa.

**Sugestão:** Ignorar os eventos `STATUS_POSTPONED` e identificar o jogo pelo confronto (casa e fora), que é único no campeonato. O Quack Bet já faz isso (`get_lista_jogos` em `src/quack_bet/endpoints_get_jogos.py` e `catalogar_novos_jogos`, issue #28), sem mudar a tierlist; dá para reaproveitar. Remover linhas exige passar pelo guardião de dados.
