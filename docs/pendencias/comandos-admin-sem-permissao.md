# Qualquer membro pode usar os comandos de administração
- Tipo: risco
- Gravidade: média
- Origem: jogos arquivados, 11/12/2026
- Onde: `commands/quack_bet_aposta.py`, `commands/quack_tierlist.py` e `commands/quack_bet_copa.py`

**O que acontece:** Só o `/arquivar_jogo` confere o cargo `quack mod`. Registrar resultado, catalogar, abrir e fechar a tierlist e ajustar pontos da Copa não conferem nada no código.

**Quando acontece:** Sempre que alguém sem cargo usar um desses comandos. Não foi verificado se há restrição configurada no próprio Discord.

**Impacto:** Alguém pode registrar um resultado errado e distribuir pontos, por engano ou de propósito, sem comando para desfazer.

**Sugestão:** Aplicar a mesma checagem do `/arquivar_jogo` aos comandos que alteram dados.
