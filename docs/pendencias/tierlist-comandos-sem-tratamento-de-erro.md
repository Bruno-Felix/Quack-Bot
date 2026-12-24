# Comandos da tierlist não avisam em algumas falhas
- Tipo: bug
- Gravidade: baixa
- Origem: botão Avançar da tierlist, 22/12/2026
- Onde: `commands/quack_tierlist.py`, `tierlist_votar`, `tierlist_abrir` e `postar_voto_publico`

**O que acontece:** Um erro do banco ao abrir a votação pessoal não é tratado; `/tierlist_abrir` quebra se `ESPORTES_CHANNEL_ID` não for um número, depois de já ter aberto a votação; e a postagem pública só trata erros HTTP do Discord.

**Quando acontece:** Com o banco travado, a variável mal configurada ou uma falha de rede.

**Impacto:** A pessoa vê uma falha genérica, embora parte da ação possa ter funcionado.

**Sugestão:** Tratar os erros nesses três pontos e avisar o que foi ou não concluído.
