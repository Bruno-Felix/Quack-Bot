# Um Cog com erro impede o bot inteiro de funcionar
- Tipo: risco
- Gravidade: média
- Origem: #46, 26/12/2026
- Onde: `main.py`, `load_commands` e `on_ready`

**O que acontece:** A primeira exceção ao carregar um Cog interrompe a carga dos demais, a sincronização dos comandos e o início do agendador. O processo continua ligado, e o log mostra só a mensagem do erro, sem o traceback.

**Quando acontece:** Quando um arquivo de `commands/` falha ao carregar, por exemplo por um import inexistente ou por JSON inválido em `src/data/social_links.json`.

**Impacto:** Os palpites não são postados nem fechados, embora o bot apareça online.

**Sugestão:** Tratar o erro por Cog, registrar o nome e o traceback e continuar com os demais.
