# A Projeção trata qualquer erro do banco como "sem jogos"
- Tipo: risco
- Gravidade: baixa
- Origem: issue #48, 27/12/2026
- Onde: `src/site/consultas_projecao.py`, `get_projecao`

**O que acontece:** Os dois `except sqlite3.OperationalError` devolvem `None` sem registrar nada. O comentário diz que o caso é banco sem tabelas, mas o mesmo erro cobre banco travado ou coluna ausente.

**Quando acontece:** Quando a leitura falha com `OperationalError`, por exemplo se o banco ficar travado além do tempo de espera do SQLite. Identificado pela leitura do código, sem reproduzir.

**Impacto:** A página mostra o estado sem jogos e a API responde 404, mesmo com os dados intactos, e o log não indica a falha. Dura só aquele acesso, porque esse resultado não fica em cache. A página "Votos" se comporta diferente: imprime e propaga o erro.

**Sugestão:** Devolver `None` só quando o arquivo não existe, como em `get_tierlist_atual`, e imprimir e propagar os demais erros.
