# A votação da tierlist expira em 10 minutos sem avisar
- Tipo: melhoria
- Gravidade: baixa
- Origem: botão Avançar da tierlist, 22/12/2026
- Onde: `commands/quack_tierlist.py`, `VotoTierlistView` (sem `on_timeout`)

**O que acontece:** Depois de 10 minutos os botões continuam na tela, mas não funcionam mais.

**Quando acontece:** Quando a pessoa demora para montar a tierlist.

**Impacto:** O clique mostra "Esta interação falhou" e as escolhas se perdem.

**Sugestão:** Ao expirar, trocar a mensagem por um aviso para usar `/tierlist_votar` de novo.
