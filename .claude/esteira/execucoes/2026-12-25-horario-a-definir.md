# Mostrar "horário a definir" nos jogos sem horário confirmado
- Data: 2026-12-25 · Issue: #39 · Branch: Bruno-Felix/mostrar-horario-a-definir-nos-jogos-sem-horario
- Pedido: nos jogos com status 0 e sem horário confirmado pela ESPN, mostrar só o dia e "horário a definir" no `/proximos_jogos`, em `/jogo/{id}` e na API do jogo (sem mudar os campos atuais), com uma função única em `src/quack_bet/quack_banco.py`. Texto completo e critérios na issue #39.
- Rota: bot e site, sem design: guardiao-dados (plano) → ⛔ plano → dev-bot → dev-site → guardiao-dados (diff), analista-qualidade e testador → documentador → revisor → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Worktree limpa, plugins iguais à tabela, sem execução anterior |
| Planejador (entrevista e plano) | concluída | 1 rodada de entrevista; plano pronto, sem decisão em aberto |
| Guardião de dados (plano) | concluída | LIBERADO COM CONDIÇÕES, nenhuma autorização de dados necessária |
| ⛔ Aprovação do plano | concluída | Aprovado pelo usuário em 2026-12-26, sem ajustes. PR #38 mergeado e branch atualizada |
| dev-bot | concluída | `quack_banco.py`, `src/utils/datas.py` (novo) e `commands/quack_bet.py` |
| dev-site | concluída | `rotas.py`, `consultas.py` e `jogo.html` |
| Guardião de dados (diff) | concluída | LIBERADO; as 6 condições cumpridas |
| Analista de qualidade | concluída | 0 sugestões |
| Testador | concluída | PASSOU nos 7 passos, sem falhas; 0 voltas de correção |
| Documentador | concluída | `quack_bet.md`, `quack_bet_aposta.md`, `site.md`, `arquitetura.md` e `CLAUDE.md`; nenhuma pendência resolvida |
| Revisor | concluída | APROVADO, sem problemas |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/42 |
| Pendências | concluída | 5 documentadas em `docs/pendencias/`; 2 já estavam documentadas |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Dependência da #28 (PR #38 aberto) | O usuário faz o merge do #38 na `develop`; esta branch é atualizada antes de implementar | usuário |
| Data dos confirmados no `/proximos_jogos` | `27/01/2027 16:00`, para todos os jogos do comando | usuário |
| Horário provisório passa sem confirmação | Manter a regra atual: o jogo some da lista no horário provisório | usuário |
| Status que podem ficar "a definir" | Só o 0; 1 a 4 sempre mostram dia e horário | assumida |
| Temporada | Só a ativa; 2026 e Copa não mudam | assumida |
| API | `/api/jogo/{id}` ganha `horario_confirmado`; `partida_data` não muda; em 2026 é sempre verdadeiro | assumida |
| `/jogos`, `/api/jogos` e `/listar_jogos` | Não mudam | assumida |
| Reinício do bot | Confirmação volta na próxima rotina ou com `/catalogar_jogos`; site com até 60 s de cache | assumida |
| Aparência do site | Só o texto do subtítulo de `/jogo/{id}`, sem etapa de design | assumida |

## Plano aprovado
Áreas afetadas: bot, site. Precisa de site: sim (sem design).

**Bot (dev-bot)**
- `src/quack_bet/quack_banco.py`: criar `horario_confirmado(temporada, status, clube_casa, clube_visitante)`. Devolve falso só com status 0, temporada ativa (`TEMPORADA_QUACK_BET`) e confronto fora de `confrontos_confirmados`. Usa `_confronto`, que já trata IDs em texto e em número.
- `src/quack_bet/quack_banco.py`, `get_proximos_jogos`: ler também `status` e devolver `horario_confirmado` em cada jogo. Filtro, ordem e limite não mudam.
- `src/utils/datas.py` (novo): `formatar_data(valor, horario_confirmado=True)` devolve `27/01/2027 16:00` ou `27/01/2027 · horário a definir`. Valor inválido segue a regra atual do site (o próprio valor, ou `-` se vazio).
- `commands/quack_bet.py`: `/proximos_jogos` mostra a data com `formatar_data`.
- `get_jogos_postagem` não muda e continua consultando `confrontos_confirmados` diretamente.

**Site (dev-site), depois do bot**
- `src/site/rotas.py`: remover a `formatar_data` local e registrar a de `src/utils/datas.py` no filtro `data`. As outras telas usam o valor padrão e não mudam.
- `src/site/consultas.py`, `get_jogo`: incluir `horario_confirmado`, calculado com a temporada da página, fora de `montar_jogo` (para não alterar `/api/jogos` nem o histórico do jogador).
- `src/site/templates/jogo.html`: passar `jogo.horario_confirmado | default(true)` ao filtro `data` no subtítulo. A Copa usa o mesmo template e não tem o campo.
- O site chama a função e nunca importa `confrontos_confirmados` pelo nome.

**Docs (documentador):** `quack_bet.md`, `quack_bet_aposta.md` e `site.md`, incluindo o `paths:` com `src/utils/datas.py` e os "Pontos de atenção" sobre horário provisório.

**Banco, comandos e agenda:** nenhuma alteração de dados, `src/schedule.py` igual; em `/proximos_jogos` muda só o texto da data.

**Como verificar** (bancos temporários, sem importar `main.py`, trocando `quack_banco.confrontos_confirmados`):
1. Função: status 0 sem confirmação dá falso e confirmado dá verdadeiro; status 1 a 4 e 2026 sempre verdadeiros; IDs em texto e em número.
2. `/proximos_jogos` com interação simulada: os dois formatos, mesmos jogos e mesma ordem.
3. `/jogo/{id}` e `/api/jogo/{id}`: texto e campo, com `partida_data` e os demais campos iguais.
4. Sincronização com ESPN simulada, `timeValid` falso e depois verdadeiro: o horário aparece depois que o cache expira.
5. Reinício: com a lista vazia, só os jogos com status 0 voltam a "a definir".
6. `/2026/...`, `/copa/...`, `/jogos` e `/api/jogos` iguais antes e depois; única diferença esperada é o campo novo em `/api/2026/jogo/{id}`.
7. Celular: `/jogo/{id}` em 390 px, com nomes de clubes longos.

**Riscos:** reinício com a ESPN fora do ar deixa todos os status 0 "a definir"; até a #40, `/jogos` mostra o horário provisório; o filtro `data` é compartilhado com outras telas.

## Impacto nos dados
Veredito: LIBERADO COM CONDIÇÕES. Só leitura e apresentação: `get_proximos_jogos` passa a ler `status`. Sem escrita, schema, migração, recálculo ou mudança de pontuação.

Condições:
1. Implementar só depois do merge do PR #38 e da atualização da branch.
2. `consultas.py` importa a função `horario_confirmado`, nunca `confrontos_confirmados`.
3. `horario_confirmado` não abre conexão, não grava e não sincroniza.
4. `status` entra no fim do `SELECT` de `get_proximos_jogos`; filtro, ordem e limite iguais.
5. `formatar_data` mantém `valor or "-"` para valor inválido, também com `horario_confirmado=False`.
6. Testes só em cópia temporária (`CAMINHO_QUACK_BET` e o caminho do site apontados para fora do projeto); nunca importar `main.py`.

Conferência do diff: LIBERADO, sem condição para o código.

## Design escolhido
Sem etapa de design: só o texto do subtítulo de `/jogo/{id}`.

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão.

## Arquivos alterados
- `src/quack_bet/quack_banco.py`
- `src/utils/datas.py` (novo)
- `commands/quack_bet.py`
- `src/site/rotas.py`
- `src/site/consultas.py`
- `src/site/templates/jogo.html`
- `.claude/rules/quack_bet.md`, `.claude/rules/quack_bet_aposta.md`, `.claude/rules/site.md`, `.claude/rules/arquitetura.md`
- `CLAUDE.md`

## Testes
Resultado: PASSOU, com cópias dos bancos em pasta temporária, ESPN e Discord simulados.
- Função e formatação: só status 0 de 2027 não confirmado dá falso; IDs em texto e número; valores inválidos iguais a antes.
- `/proximos_jogos`: os dois formatos, mesmos jogos e mesma ordem.
- `/jogo/{id}` e `/api/jogo/{id}`: texto e campo corretos, `partida_data` igual.
- Sincronização simulada: o horário aparece depois dos 60 s de cache.
- Reinício: só os jogos com status 0 voltam a "a definir".
- Regressão: 1.300 URLs comparadas com o HEAD; 380 diferenças, todas o campo novo em `/api/2026/jogo/{id}`.
- Navegador em 1280 px e 390 px: sem rolagem horizontal, subtítulo em uma linha.

Não testado: Discord real, ESPN real, fuso da Square Cloud, projeção de 2027 com dados. As bandeiras da Copa saíram em branco na captura de celular, causa não investigada (HTML idêntico ao do HEAD).

## Revisão
APROVADO. O diff entrega o pedido e o plano, sem item a mais nem faltando. `arquitetura.md` e `CLAUDE.md` não estavam na lista de docs do plano, mas só descrevem esta mudança.

## Fora do escopo

### `/proximos_jogos` compara a data com a hora do servidor, sem fuso
- Tipo: bug
- Gravidade: média
- Onde: `src/quack_bet/quack_banco.py`, `get_proximos_jogos` (`datetime.now()` sem `ZoneInfo`)

**O que acontece:** a hora atual vem do relógio do servidor, mas `partida_data` está no horário de Brasília.
**Quando acontece:** quando o servidor roda em UTC. Fuso da Square Cloud não confirmado.
**Impacto:** os jogos somem da lista 3 horas antes de começar. O `.claude/rules/quack_bet.md` descreve o efeito ao contrário: diz que jogos já iniciados continuam aparecendo.
**Sugestão:** usar a hora de Brasília, como `get_jogos_postagem` já faz, e corrigir o doc.

- Etapa: planejador
- Destino: documentada em docs/pendencias/proximos-jogos-sem-fuso.md

### `/listar_jogos` mostra horário provisório como certo
- Tipo: melhoria
- Gravidade: baixa
- Onde: `commands/quack_bet_aposta.py`, `listar_jogos`

**O que acontece:** o comando mostra a data do banco sem dizer se a ESPN já confirmou o horário.
**Quando acontece:** em `/listar_jogos status: 0`, com os jogos de 2027 catalogados.
**Impacto:** o comando é aberto a todos, então alguém pode se programar para a hora errada.
**Sugestão:** usar a mesma função de horário confirmado criada nesta task.

- Etapa: planejador
- Destino: documentada em docs/pendencias/listar-jogos-mostra-horario-provisorio.md

### `/proximos_jogos` mostra jogos arquivados com data futura
- Tipo: bug
- Gravidade: baixa
- Onde: `src/quack_bet/quack_banco.py`, `get_proximos_jogos`

**O que acontece:** a consulta filtra só pela data, sem olhar o status.
**Quando acontece:** quando um jogo é arquivado antes da data prevista.
**Impacto:** o jogo aparece como próximo, com dia e horário, mas não receberá palpites.
**Sugestão:** excluir o status 4 da consulta.

- Etapa: planejador
- Destino: já documentada em docs/pendencias/proximos-jogos-mostra-arquivados.md

### Jogo adiado pode mostrar o dia antigo como se ainda valesse
- Tipo: risco
- Gravidade: baixa
- Onde: `src/quack_bet/endpoints_get_jogos.py`, `get_lista_jogos` (ignora `STATUS_POSTPONED`)

**O que acontece:** a sincronização ignora eventos adiados, então o banco mantém a `partida_data` antiga. Com este plano, o jogo aparecerá como "dia antigo · horário a definir".
**Quando acontece:** quando a ESPN marca como adiado um jogo com status 0, até ela publicar a nova data.
**Impacto:** quem consulta `/proximos_jogos` ou `/jogo/{id}` pode achar que só falta o horário, quando o dia também mudou. Nenhum dado é alterado, e hoje o jogo já aparece com o dia e a hora antigos.
**Sugestão:** guardar em memória também os confrontos adiados e mostrar "data a definir" para eles.

- Etapa: guardiao-dados (plano)
- Destino: documentada em docs/pendencias/jogo-adiado-mostra-dia-antigo.md

### `/proximos_jogos` sem jogos futuros envia um campo de embed com valor vazio
- Tipo: bug
- Gravidade: baixa
- Onde: `commands/quack_bet.py`, `proximos_jogos` (ramo `if not lista_jogos`)

**O que acontece:** o campo "Sem jogos agendados" é criado com `value=f""`. A API do Discord exige valor não vazio, então o envio deve falhar. Não testado, porque a esteira não conecta ao Discord.
**Quando acontece:** quando não há jogo com data futura no banco da temporada ativa.
**Impacto:** quem usa o comando fica sem resposta, em vez de ver o aviso.
**Sugestão:** pôr o texto na descrição do embed, ou dar um valor não vazio ao campo.

- Etapa: dev-bot
- Destino: documentada em docs/pendencias/proximos-jogos-vazio-com-campo-sem-valor.md

### `/proximos_jogos` anota a interação como `discord.Integration`
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `commands/quack_bet.py`, assinatura de `proximos_jogos` (linha 19)

**O que acontece:** o parâmetro `interaction` está anotado como `discord.Integration`, mas o tipo correto é `discord.Interaction`.
**Quando acontece:** na análise estática, em que o `pyright` acusa 3 erros nas linhas 18, 20 e 46. Sem sinal de efeito na execução.
**Impacto:** quem desenvolve fica sem checagem de tipo e autocompletar corretos nesse comando, e os erros podem esconder avisos reais.
**Sugestão:** trocar a anotação para `discord.Interaction`.

- Etapa: analista-qualidade
- Destino: documentada em docs/pendencias/proximos-jogos-com-tipo-de-interacao-errado.md

### A ordem de jogadores empatados na liderança muda entre reinícios
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/consultas.py`, `get_liderancas` (`jogadores.sort` com chave `(-dias, -vezes)`)

**O que acontece:** a lista é montada percorrendo um `frozenset` de líderes. Quem empata em dias e vezes fica numa ordem que depende do processo, e as cores são distribuídas seguindo essa ordem.
**Quando acontece:** quando há empate, entre execuções diferentes do bot. Visto no `/api/2026/ranking` com o banco de 2026.
**Impacto:** quem vê o ranking pode encontrar os empatados em outra ordem, e possivelmente com outra cor, depois de um reinício. Nenhum dado é alterado.
**Sugestão:** acrescentar `user_id` como último critério da ordenação.

- Etapa: testador
- Destino: já documentada em docs/pendencias/lideranca-com-empate-muda-de-ordem.md
