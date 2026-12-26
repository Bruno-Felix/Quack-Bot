# As cópias das oitavas da Copa ainda podem ser postadas e pontuadas
- Tipo: risco
- Gravidade: baixa
- Origem: remoção de comandos sem uso (issue #41), 26/12/2026
- Onde: `src/quack_bet_copa/quack_copa_banco.py`, `postar_rodada_copa`; `commands/quack_bet_copa.py`, comando `/postar_rodada_copa`; jogos 105 a 110 do banco da Copa

**O que acontece:** Os seis jogos duplicados das oitavas estão em status 0, na rodada 5. A postagem seleciona os jogos só por `rodada_id` e `status = 0`, sem olhar a data.

**Quando acontece:** Se alguém usar `/postar_rodada_copa rodada:5`, que não confere permissão.

**Impacto:** Jogos já disputados voltariam ao canal. Com o status 1, o fechamento automático (`:00` e `:30`) encerra os palpites no ciclo seguinte, e `/registrar_resultado_copa` somaria +3 por acertador ao ranking encerrado. O site, que hoje esconde esses jogos (status 0 sem `message_id`), passaria a mostrá-los.

**Sugestão:** Impedir a postagem de jogos com data passada, ou encerrar os seis no banco, com backup e aprovação.
