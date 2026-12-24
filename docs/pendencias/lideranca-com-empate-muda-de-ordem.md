# Empatados em dias na liderança podem trocar de ordem
- Tipo: bug
- Gravidade: baixa
- Origem: times de 2027, 22/12/2026
- Onde: `src/site/consultas.py`, `get_liderancas`

**O que acontece:** A ordenação usa dias e vezes na liderança, sem um último critério. Em empate, vale a ordem interna de um conjunto, que pode mudar quando o bot reinicia.

**Quando acontece:** Quando dois jogadores têm os mesmos dias e as mesmas vezes na liderança.

**Impacto:** A ordem e a cor deles podem mudar sem motivo aparente.

**Sugestão:** Desempatar por um critério fixo, como o ID do usuário.
