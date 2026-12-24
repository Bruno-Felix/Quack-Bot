# Uma votação aberta fica presa se a temporada da tierlist mudar
- Tipo: risco
- Gravidade: baixa
- Origem: bancos por ano, 22/12/2026
- Onde: `src/quack_tierlist/tierlist_banco.py`, `get_votacao_aberta`, `salvar_voto` e `fechar_votacao`

**O que acontece:** Essas funções usam sempre o banco da temporada ativa. Ao trocar `TEMPORADA_TIERLIST`, a votação aberta fica no banco antigo, que passa a ser só leitura.

**Quando acontece:** Na virada de temporada com uma votação aberta.

**Impacto:** Ela não pode mais ser votada nem fechada. Hoje a proteção é só a orientação na documentação.

**Sugestão:** Avisar na inicialização se houver votação aberta no banco da temporada anterior.
