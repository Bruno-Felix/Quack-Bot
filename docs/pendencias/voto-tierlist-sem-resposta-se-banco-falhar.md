# O voto da tierlist fica sem resposta se o banco falhar
- Tipo: bug
- Gravidade: média
- Origem: botão Avançar da tierlist, 22/12/2026
- Onde: `commands/quack_tierlist.py`, `VotoTierlistView.confirmar`

**O que acontece:** Ao salvar o voto, o código só trata `ValueError`. Um erro do SQLite não é tratado.

**Quando acontece:** Ao confirmar o voto com o banco travado, por exemplo.

**Impacto:** A pessoa vê "Esta interação falhou" e não sabe se o voto foi registrado.

**Sugestão:** Tratar `sqlite3.Error`, registrar no log e avisar que o voto não foi salvo.
