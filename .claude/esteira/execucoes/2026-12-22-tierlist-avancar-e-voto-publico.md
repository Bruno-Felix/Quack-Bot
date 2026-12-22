# Tierlist: botão Avançar e voto público no chat
- Data: 2026-12-22 · Branch: develop
- Pedido: Na votação da tierlist (/tierlist_votar, commands/quack_tierlist.py): (1) adicionar um botão "Avançar ➡️" para ir ao próximo tier — escolher no menu não avança mais sozinho; a escolha fica marcada no menu (pode trocar antes de avançar) e o Avançar só habilita com os N times do tier selecionados; Voltar e Recomeçar continuam. (2) Após confirmar o voto, postar um embed público no mesmo canal onde a pessoa usou /tierlist_votar, com o voto dela (título "🗳️ Voto de {nome} · Brasileirão {ano} · rodada N", os 5 tiers e o avatar). Se a pessoa votar de novo, posta de novo com o título "Voto atualizado de {nome}". Sem mudanças de banco/schema.

## Plano aprovado
Só `commands/quack_tierlist.py`. TierSelect marca a escolha pendente (`SelectOption default=True`) e o callback grava `view.pendente`; botão "Avançar ➡️" (primary, desativado sem pendente) move pendente para `escolhas[tier]`; Voltar devolve o tier anterior como pendente (times já marcados, Avançar ativo); Recomeçar limpa tudo; embed privado mostra o pendente. `confirmar()`: validar_tiers → usuario_ja_votou (falha → usa self.ja_votou) → salvar_voto → edita a mensagem privada → `interaction.channel.send(embed_voto)` em try/except discord.HTTPException (e channel None); na falha, log + followup efêmero "✅ Voto registrado, mas não consegui postar no canal". `embed_voto` reaproveita embed_tierlist, título "🗳️ Voto de {nome} · Brasileirão {ano} · rodada {N} {EMOJI_BRASILEIRAO}" ou "🗳️ Voto atualizado de ...", thumbnail display_avatar, nome display_name. Precisa de site: não.

Decisões do usuário: Voltar com times marcados; emoji do Brasileirão no título; falha ao postar avisa só a pessoa.

## Impacto nos dados
LIBERADO COM CONDIÇÕES: nenhuma alteração de schema/dados; 1 SELECT novo (`usuario_ja_votou`) no banco ativo de 2027. Condições: postar só após salvar_voto sem erro; falha ao postar não toca no banco; falha no SELECT não impede o voto; diff só em `commands/quack_tierlist.py`; sem backup necessário.
## Design escolhido
Não se aplica (só bot).
## Sugestões de qualidade (aceitas / recusadas)
Aceitas: Q1 (guard clause em postar_voto_publico + AVISO_SEM_POSTAGEM), Q2 (listar_clubes), Q3 (ja_votou_agora), Q4 (sufixo_votacao). Recusadas: nenhuma.
Guardião (diff): APROVADO.
## Arquivos alterados
- `commands/quack_tierlist.py`
## Testes
PASSOU (14 checks): py_compile, pyright 0 erros, diff só em commands/quack_tierlist.py, fluxo completo com clubes reais de 2027 e 2026, Avançar/Voltar/Recomeçar, ordem salvar→send, embed público (título, 5 tiers 3-5-5-5-2, thumbnail), voto atualizado, exceção no SELECT, Forbidden, canal None, ValueError. Não testado: renderização real no Discord, HTTPException não-Forbidden, timeout.
Documentação: `.claude/rules/quack_tierlist.md` (linha de /tierlist_votar e ponto de atenção 8 sobre permissões/revotos). CLAUDE.md e README.md conferidos, sem mudança.
## Revisão
APROVADO. Menores (sem correção): exceção fora de HTTPException ao montar o embed público não gera o aviso privado (improvável); Recomeçar aparece no tier 1 com só a escolha pendente (aceitável); Avançar com tamanho errado não avisa (impossível na prática).
## Fora do escopo
| Etapa | Arquivo | Problema | Gravidade |
|---|---|---|---|
| revisor | commands/quack_tierlist.py | `confirmar` só trata ValueError do salvar_voto; sqlite3.Error deixa a interação sem resposta (pré-existente) | média |
| planejador | commands/quack_tierlist.py | VotoTierlistView sem on_timeout: após 10 min o clique dá "Esta interação falhou" | baixa |
| planejador | commands/quack_tierlist.py | interaction_check devolve False sem responder (não ocorre: mensagem efêmera) | baixa |
| planejador | commands/quack_tierlist.py | /tierlist_abrir usa guilds[0] e int(ESPORTES_CHANNEL_ID) sem tratar valor inválido | baixa |
| guardião/testador/revisor | commands/quack_tierlist.py, tierlist_banco.py | SQLite síncrono dentro do event loop (padrão do projeto) | baixa |
| guardião | src/quack_tierlist/tierlist_banco.py | salvar_voto não confere a temporada da votação contra o banco ativo (risco só se virar a temporada com view aberta) | baixa |
| guardião | src/quack_tierlist/tierlist_banco.py | abrir_votacao não é atômico (dois /tierlist_abrir simultâneos) | baixa |
| revisor | commands/quack_tierlist.py | /tierlist_votar chama usuario_ja_votou sem try (erro de banco impede abrir a votação) | baixa |
| testador/documentador | commands/quack_tierlist.py | postar_voto_publico só captura discord.HTTPException; Select com default não testado no Discord real | baixa |
| dev-bot | commands/quack_tierlist.py | clear_items() e view=None redundantes no ramo de ValueError (pré-existente) | baixa |
