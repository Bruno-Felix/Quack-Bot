# Se a ESPN trocar o ID de um jogo, ele fica duplicado na projeção
- Tipo: risco
- Gravidade: média
- Origem: times de 2027, 22/12/2026
- Onde: `src/quack_tierlist/tierlist_banco.py`, `salvar_partidas`

**O que acontece:** A sincronização insere e atualiza jogos pelo ID, mas nunca remove os que sumiram da ESPN.

**Quando acontece:** Se a ESPN recriar um jogo com outro ID. Não há registro de que já tenha acontecido.

**Impacto:** O confronto conta duas vezes na projeção. O único aviso é o total acima de 380, no `/tierlist_sincronizar`; a sincronização automática não avisa.

**Sugestão:** Identificar o jogo pelo confronto (casa e fora), que é único no campeonato. Remover linhas exige passar pelo guardião de dados.
