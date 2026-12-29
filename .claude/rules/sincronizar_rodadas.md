---
paths:
    - 'commands/sincronizar_rodadas.py'
    - 'commands/quack_bet_aposta.py'
    - 'src/quack_bet/sincronizar_rodadas.py'
    - 'src/utils/rodadas_br.py'
    - 'src/data/rodadas_br_2027.json'
    - 'src/quack_bet/quack_banco.py'
    - 'src/utils/bancos.py'
    - 'src/utils/triples_colors.py'
---

# Sincronizar rodadas (TEMPORÁRIO)

**Arquivo:** `commands/sincronizar_rodadas.py` — Cog `SincronizarRodadas`
**Lógica/dados:** `src/quack_bet/sincronizar_rodadas.py` · banco `data/quack_bet/quack_bet_2027_br.db`

Comando para usar **uma vez** (issue #60): grava a rodada nos jogos que já estavam no banco antes da coluna `jogos.rodada`. Jogos novos e recadastrados já entram com a rodada pela sincronização ([quack_bet_aposta.md](quack_bet_aposta.md#rodada-do-jogo)).

## `/sincronizar_rodadas`

**Parâmetros:** nenhum.
**Permissão:** só o cargo `quack mod` (`QUACK_MOD_ROLE_ID`). Sem o cargo, ou fora de um servidor, a resposta é `❌ Só quack mods podem sincronizar as rodadas.`, efêmera.
**Resposta:** pública.

1. Se o Cog `QuackBetApostas` não estiver carregado → recusa, sem gravar.
2. Sob a trava `trava_jogos` (a da rotina, do `/catalogar_jogos`, do registro manual de resultado e do `/arquivar_jogo`), `sincronizar_rodadas()` em `asyncio.to_thread`:
   - lê o JSON de rodadas da `TEMPORADA_QUACK_BET`. Ausente, inválido, vazio ou temporada sem entrada → `ValueError`, sem gravar;
   - numa única transação (`BEGIN IMMEDIATE`; `rollback` em erro), compara **todos** os jogos, em qualquer status, pelo confronto;
   - `UPDATE jogos SET rodada = ? WHERE id = ?` só onde a rodada está vazia ou é diferente do JSON. Nenhuma outra coluna ou tabela muda;
   - confronto fora do JSON não é alterado (uma rodada já gravada continua).
3. Erro → `❌ Erro ao sincronizar as rodadas: {erro}` e "Nada foi gravado.", com `[sincronizar_rodadas] ERRO` no log.
4. Os jogos atualizados com status 1 ou 2 e `message_id` entram em `embeds_pendentes`, e `editar_embeds_pendentes()` edita as mensagens originais. Falha na edição fica pendente para a rotina.
5. Embed `Quack Bet • Rodadas sincronizadas`: "Atualizados", "Já estavam certos" e "Sem rodada". Os jogos sem rodada são listados (confronto e `partida_id`), com corte em "e mais N" no limite de 4096 caracteres.

**Log:** `[rodadas] jogo id=… rodada A -> B` para cada valor já preenchido que foi trocado, e uma linha com os totais.

Rodar de novo, sem mudança no JSON, não altera nada.

## Como remover

Depois de rodar em produção e conferir, numa task própria:
1. apagar `commands/sincronizar_rodadas.py` e `src/quack_bet/sincronizar_rodadas.py` (nenhum outro arquivo os importa);
2. apagar este doc, a linha dele no índice do [README.md](README.md) e as menções ao comando no `CLAUDE.md`, em [quack_bet_aposta.md](quack_bet_aposta.md), em [arquitetura.md](arquitetura.md), em [site.md](site.md) (ponto de atenção 17), em `docs/pendencias/comandos-admin-sem-permissao.md` e no roteiro de `docs/planejamento_brasileirao_2027.md`.

Ficam: `src/utils/rodadas_br.py`, `src/data/rodadas_br_2027.json` e a coluna `jogos.rodada`. No start seguinte, o `bot.tree.sync()` tira o comando do Discord.

---

## Pontos de atenção

1. **Sobrescreve sem confirmação:** rodada diferente do JSON é trocada; o valor anterior só fica no log.
2. **Linha de jogo remarcado:** a lista de remarcados fica só em memória. Se o bot reiniciar e o comando editar a mensagem de um jogo remarcado, a linha "Jogo remarcado…" some.
3. **Só a mensagem original é editada:** avisos de encerramento, de resultado e de arquivamento já enviados não mudam.
4. **JSON lido uma vez:** `carregar_rodadas` tem cache, então uma correção no arquivo só vale depois de reiniciar o bot.
