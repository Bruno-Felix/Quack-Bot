# O aviso sem verde da página Votos supõe sempre a marca azul
- Tipo: bug
- Gravidade: baixa
- Origem: issue #48, 27/12/2026
- Onde: `src/site/templates/votos.html`, bloco `{% if not votos.tem_verde %}`

**O que acontece:** O aviso diz que o ranking segue "os times iguais à tierlist do servidor", o que só vale com a marca azul.

**Quando acontece:** Se a votação for amarela e o verde sumir depois. Exige dado anormal, como um placar apagado pela ESPN ou um 21º clube na tabela. Identificado pela leitura do código.

**Impacto:** O texto contradiz a coluna mostrada na página.

**Sugestão:** Montar o texto pela marca fixa da votação.
