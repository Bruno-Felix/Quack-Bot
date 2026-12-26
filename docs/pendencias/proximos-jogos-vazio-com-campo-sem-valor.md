# `/proximos_jogos` sem jogos futuros envia um campo de embed com valor vazio
- Tipo: bug
- Gravidade: baixa
- Origem: #39, 26/12/2026
- Onde: `commands/quack_bet.py`, `proximos_jogos` (ramo `if not lista_jogos`)

**O que acontece:** o campo "Sem jogos agendados" é criado com `value=f""`. A API do Discord exige valor não vazio, então o envio deve falhar. A recusa não foi confirmada: não foi testada, porque a esteira não conecta ao Discord.

**Quando acontece:** quando não há jogo com data futura no banco da temporada ativa.

**Impacto:** se o envio falhar, quem usa o comando fica sem resposta, em vez de ver o aviso.

**Sugestão:** pôr o texto na descrição do embed, ou dar um valor não vazio ao campo.
