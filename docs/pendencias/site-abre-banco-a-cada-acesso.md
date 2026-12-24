# O site abre o banco a cada acesso, mesmo com a página em cache
- Tipo: melhoria
- Gravidade: baixa
- Origem: bancos por ano e times de 2027, 22/12/2026
- Onde: `src/site/rotas.py`, `tem_quack_bet`; `src/site/consultas.py`, `existe_banco`

**O que acontece:** A checagem de existência do banco roda antes do cache, para mostrar o banco assim que ele aparecer.

**Quando acontece:** Em todo acesso a ranking, jogos, jogo e jogador.

**Impacto:** Custo pequeno, limitado pelo controle de acessos por IP.

**Sugestão:** Guardar em cache só a resposta positiva.
