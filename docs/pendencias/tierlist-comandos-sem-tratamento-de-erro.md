# Comandos da tierlist não avisam em algumas falhas
- Tipo: bug
- Gravidade: baixa
- Origem: botão Avançar da tierlist, 22/12/2026; issue #48, 27/12/2026
- Onde: `commands/quack_tierlist.py`, `tierlist`, `tierlist_votar`, `tierlist_abrir` e `postar_voto_publico`

**O que acontece:** Um erro do banco ao abrir a votação pessoal não é tratado; `/tierlist_abrir` quebra se `QUACK_BOT_CHANNEL_ID` não for um número, depois de já ter aberto a votação; e a postagem pública só trata erros HTTP do Discord. Em `/tierlist`, com e sem `pessoa`, uma exceção depois do `defer()` vai só para o log. Não há tratador geral de erros de `app_commands` no projeto (só `/arquivar_jogo` tem um tratador). O caso de `/tierlist` foi identificado pela leitura do código, sem reproduzir.

**Quando acontece:** Com o banco travado ou com falha na leitura do banco da tierlist, a variável mal configurada ou uma falha de rede.

**Impacto:** A pessoa vê uma falha genérica ou fica sem mensagem, sem saber que falhou, embora parte da ação possa ter funcionado.

**Sugestão:** Tratar os erros nesses pontos e avisar o que foi ou não concluído, ou criar um tratador geral em `bot.tree` que responda com um aviso, o que também ajudaria `comandos-quack-bet-sem-resposta-em-erro.md`.
