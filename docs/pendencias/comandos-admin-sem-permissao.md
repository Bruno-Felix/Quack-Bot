# Qualquer membro pode usar os comandos de administração
- Tipo: risco
- Gravidade: média
- Origem: jogos arquivados, 11/12/2026
- Onde: `commands/quack_bet_aposta.py` e `commands/quack_tierlist.py`

**O que acontece:** Só o `/arquivar_jogo` (e o temporário `/sincronizar_rodadas`) confere o cargo `quack mod`. Registrar resultado, catalogar e abrir ou fechar a tierlist não conferem nada no código.

**Quando acontece:** Sempre que alguém sem cargo usar um desses comandos. Não foi verificado se há restrição configurada no próprio Discord.

**Impacto:** Alguém pode registrar um resultado errado e distribuir pontos, por engano ou de propósito, sem comando para desfazer. Desde a #29, o `/catalogar_jogos` também conta como detecção de adiamento e pode apagar jogo e palpites (só na segunda detecção, 20 minutos ou mais depois da primeira).

**Sugestão:** Aplicar a mesma checagem do `/arquivar_jogo` aos comandos que alteram dados.
