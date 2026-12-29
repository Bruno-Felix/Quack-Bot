# Planejamento — Quack Bet Brasileirão 2027

Documento de decisões e pendências para a temporada 2027 do Quack Bet (Brasileirão). Os números vêm do banco do Brasileirão 2026 (`quack_bet_2026_br.db`, antes `quack_bet.db`) em 10/12/2026: 369 jogos finalizados, 43 jogadores, cerca de 25 palpites por jogo.

## Decisões tomadas

### Pontuação por faixa de raridade

Cada acertador ganha pontos conforme a **fração dos palpites do jogo que acertou o resultado**. Quanto menos gente acertou, mais vale o acerto.

| Fração de acertadores | 2026 (recalculada) | 2027 em diante |
|---|---|---|
| até 25% | 200 | **250** |
| até 50% | 150 | **200** |
| até 75% | 100 | **150** |
| acima de 75% | 50 | **100** |

- O limite entra na faixa mais rara: 3 acertos em 12 palpites (25%) ficam na primeira faixa.
- Ninguém acertou → ninguém pontua.
- **2026:** a temporada inteira é recalculada com 200/150/100/50, substituindo a regra antiga.
- **2027:** 250/200/150/100, já configurada no código.
- No código, a regra fica em `FAIXAS_POR_TEMPORADA`, em `src/quack_bet/quack_banco.py`. A temporada de cada jogo é o ano de `partida_data`. Um ano sem entrada usa a regra mais recente: 2028 usaria a de 2027.

### Por que mudar

A regra antiga pagava `total de palpites ÷ acertadores`, sem teto. Uma zebra acertada por uma só pessoa pagava cerca de 25 pontos, contra cerca de 1 de um resultado óbvio. Isso premiava **ir contra a maioria**, mais do que acertar.

- O líder de 2026 (tuca) palpitou em 98% dos jogos. Mas escolheu a opção **menos votada em 54%** deles (o 2º colocado fez isso em 17%), e a opção que ele escolhia tinha em média 24% dos votos.
- Ele acertou 121 jogos e o 2º colocado, 173. Mesmo assim, terminava com 680 pontos contra 415.
- **Numa simulação, quem escolhesse sempre a opção menos votada, sem olhar o jogo, terminaria em 1º**, com 22% a mais que o tuca.

### Por que as faixas funcionam

O grupo **superestima o favorito**: as opções pouco votadas vencem mais do que os votos indicam. As faixas pagam um prêmio do tamanho do risco que os dados mostram.

| Faixa da opção | Taxa de vitória | % médio de votos | Pontos esperados por palpite (250/200/150/100) |
|---|---|---|---|
| até 25% dos votos | 24% | 14% | 60 |
| 25–50% | 34% | 36% | 69 |
| 50–75% | 48% | 64% | 72 |
| 75–100% | 59% | 84% | 59 |

- Com 250/200/150/100, o ganho médio por palpite fica parecido em todas as faixas (59 a 72). Ir com a maioria ou contra ela rende quase o mesmo; o que separa os jogadores é acertar mais do que a média.
- A regra **neutra** pelos dados seria cerca de 250/175/125/100. A 250/200/150/100 paga um pouco melhor as faixas do meio, o que dá uma leve vantagem a quem palpita no que acredita.
- O **empate** é a grande zebra: 22% dos palpites, mas 27% dos jogos. Dos 98 empates de 2026, 97 ficaram nas duas faixas mais raras.

### Simulações com a temporada 2026

Ranking simulado de cada regra (posição do jogador real ou de uma estratégia fixa):

| Regra | tuca | caique | Sempre a menos votada | Sempre a mais votada | Sempre mandante |
|---|---|---|---|---|---|
| Antiga (total ÷ acertadores) | 1º | 2º | **1º** | 16º | 2º |
| 200/150/100/50 (2026) | 1º | 2º | 3º | 6º | 1º |
| 250/175/125/100 | 2º–3º | 1º | 6º | 6º | 1º |
| **250/200/150/100 (2027)** | 4º | 1º | 11º | 6º | 1º |
| 200/150/120/100 | 6º | 1º | 13º | 4º | 1º |
| Só acertos | 16º | 1º | 22º | 1º | 1º |

Top 5 de 2026 em cada regra:

| Pos. | 200/150/100/50 (2026) | 250/200/150/100 (2027) |
|---|---|---|
| 1 | tuca · 19.800 | caique · 27.950 |
| 2 | caique · 19.300 | raion · 26.750 |
| 3 | raion · 18.350 | atsumu · 26.050 |
| 4 | atsumu · 18.200 | tuca · 25.850 |
| 5 | Sid · 17.900 | Sid · 25.750 |

Ressalva: a simulação usa os palpites como foram feitos. Com a regra nova, as pessoas devem mudar de estratégia.

## Catalogação pela ESPN (issue #28)

A API do Cartola está encerrada, então os jogos de 2027 vêm da ESPN, a temporada inteira de uma vez. Decisões (25/12/2026):
- o jogo é identificado pelo confronto (mandante x visitante);
- `partida_id` e `partida_data` são atualizados automaticamente nos jogos com status 0 ou 1 (desde a #29, a data também no status 2);
- só é postado jogo com horário confirmado, até 5 dias antes;
- os horários confirmados ficam em memória: após reiniciar com a ESPN fora do ar, nada é postado até ela voltar.

As decisões da #28 sobre adiamento (eventos adiados ignorados; jogo postado sem nova data fecha na data antiga) foram substituídas pelas da #29.

## Jogos adiados (issue #29)

Decisões (28/12/2026), só para jogos com status 1 ou 2:
- mudança de até 5 dias de calendário, inclusive antecipação: mantém os palpites e só atualiza a data;
- mais de 5 dias com horário confirmado, ou adiado sem data: apaga o jogo e os palpites, edita a mensagem antiga e reposta perto da nova data;
- a exclusão é automática, sem confirmação de um mod, e antes grava uma cópia em `data/quack_bet/quack_bet_2027_br_palpites_apagados.jsonl`;
- só apaga após duas detecções com 20 minutos ou mais entre elas, e no máximo 10 jogos por sincronização;
- nova data passada ou a menos de 1 hora: não apaga, um mod decide.

Detalhes em [.claude/rules/quack_bet_aposta.md](../.claude/rules/quack_bet_aposta.md#jogos-adiados).

### Roteiro de deploy

1. Com o bot ainda ligado, conferir `/listar_jogos` com status 1 e 2. Se os dois vierem vazios, isso basta como prévia.
2. Parar o bot e fazer backup de todos os `.db`, sem `-journal`, `-wal` ou `-shm` pendentes. Guardar uma cópia **fora do servidor**.
3. Se houver jogo com status 1 ou 2, fazer antes de ligar uma prévia, **sem gravar**, dos jogos que seriam apagados e dos de status 2 que mudariam de data. Não há ferramenta para isso.
4. Enviar o código **sem** `data/` nem `*.db`. Não sobrescrever o `.jsonl` do servidor, se já existir.
5. Ligar e acompanhar no log as linhas `[adiamento]` e `[sincronizacao] jogo id=...`.
6. Incluir o `.jsonl` no backup periódico, junto com `quack_bet_2027_br.db`.

## Resultado pelo placar (issue #56)

Decisões (28/12/2026):
- o placar é a única informação de resultado, usada nos palpites e na projeção, venha da ESPN ou de um `quack mod`; o primeiro registro é definitivo;
- o bot registra sozinho após o mesmo placar final em duas consultas com 20 minutos ou mais;
- sem resultado 2h30 após o início, avisa no canal uma vez;
- `/registrar_resultado` passa a receber os gols, só para `quack mod`, a partir de 1h45 do início e com confirmação;
- jogo adiado em mais de 5 dias que não foi apagado gera aviso, sem pontuar;
- palpites e projeção são gravados juntos: se o banco da tierlist falhar, ninguém pontua até resolver.

Detalhes em [.claude/rules/quack_bet_aposta.md](../.claude/rules/quack_bet_aposta.md#registro-do-resultado).

## Rodada dos jogos (issue #60)

Decisões (28/12/2026): a rodada vem da tabela da CBF (`src/data/rodadas_br_2027.json`), fica na coluna nova `jogos.rodada` de `quack_bet_2027_br.db` e aparece no bot e no site. A sincronização grava a rodada só em jogo inserido ou recadastrado. Os jogos já cadastrados são preenchidos pelo comando temporário `/sincronizar_rodadas` ([.claude/rules/sincronizar_rodadas.md](../.claude/rules/sincronizar_rodadas.md)).

## Roteiro de deploy das issues #56 e #60

1. Subir **antes de 27/01/2027**, data do primeiro jogo, e de preferência antes de 22/01/2027, quando começam as primeiras postagens. Um jogo finalizado pelo comando antigo de resultado fica sem placar na projeção, porque a sincronização não grava placar em jogo finalizado.
2. Prévia, ainda com o bot no ar: numa cópia recente do banco de produção, rodar a criação da coluna e a gravação das rodadas, e conferir (ver [como_testar.md](como_testar.md)).
3. Parar o bot e, **antes do primeiro start**, copiar **juntos**, para fora do servidor, `quack_bet_2027_br.db`, `quack_bet_2027_br_tierlist.db` e o `.jsonl` dos jogos adiados, os que existirem (além do backup dos demais `.db`). O primeiro start cria a coluna `jogos.rodada`.
4. Conferir que os dois bancos não têm `-journal`, `-wal` nem `-shm` ao lado, que o da tierlist existe e que `PRAGMA journal_mode` é `delete` nos dois.
5. Enviar o código **sem** a `data/` da raiz e sem `*.db`, mas **com** a `src/data/`, onde está o JSON das rodadas.
6. Ligar e conferir no log "Schedule Sincronizado!!", a lista "Comandos sincronizados:" completa e a falta de `[rodadas] AVISO`. Acompanhar as linhas `[resultado]`.
7. Usar `/sincronizar_rodadas` (cargo `quack mod`), de preferência antes de 22/01/2027.
8. Conferir a rodada em `/jogos` e em `/proximos_jogos`. Depois, abrir a task para remover o comando.

Se os bancos de 2027 ainda não existirem em produção (virada feita junto com este deploy), não há o que copiar, conferir antes de ligar nem preencher: os jogos já entram com a rodada. Nesse caso, fazer a conferência do item 4 depois de ligar.

O backup e a restauração dos dois bancos são sempre feitos juntos. **Caminho de volta:** o código anterior às duas issues funciona com a coluna a mais, mas a sincronização volta a sobrescrever os placares registrados na mão.

## Pendências antes do início de 2027

### 1. Virada de temporada (obrigatório)

**Decidido: um banco por temporada.** O banco de 2026 foi renomeado de `quack_bet.db` para `quack_bet_br_2026.db` (feito em produção em 10/12/2026) e depois padronizado como `quack_bet_2026_br.db`, em `data/quack_bet/`, no padrão `quack_bet_{ano}_{competicao}[_{sufixo}].db`. O ano ativo fica em `TEMPORADA_QUACK_BET`, em `src/utils/bancos.py`.

O banco não separa temporadas por dentro (`usuarios.pontos` e `acertos` são acumulados, e `jogos` não tem coluna de temporada), então **a troca precisa ser feita antes de catalogar o primeiro jogo de 2027**. Senão os pontos de 2027 somam em cima dos de 2026.

**Código pronto (issue #28):** `TEMPORADA_QUACK_BET = 2027`, falta o deploy. No start, o bot cria `data/quack_bet/quack_bet_2027_br.db` vazio, com todos em 0 ponto; `quack_bet_2026_br.db` fica intacto no servidor e é lido pelo site em `/2026`. A regra de 2027 (250/200/150/100) já vale pela data dos jogos; nada a mudar em `FAIXAS_POR_TEMPORADA`.

#### Roteiro de deploy da virada

**Antes de parar o bot:**
1. Conferir em produção que `/listar_jogos` com status 0, 1 e 2 vem vazio nos três. Depois da virada, o bot não registra mais resultados de 2026.
2. Conferir que os totais de 2026 em produção batem com os da cópia local: 369 jogos com status 3, 11 com status 4, 383.450 pontos e 3.498 acertos.
3. Rodar `/tierlist_sincronizar` para confirmar que a ESPN aceita a Square Cloud.

**Deploy:**
1. Parar o bot e **só então** fazer backup de todos os `.db`, sem `-journal`, `-wal` ou `-shm` pendentes. Guardar o hash e os totais do banco de 2026.
2. Guardar **fora do servidor** uma cópia de `data/quack_bet/quack_bet_2026_copa.db` (#44). O bot não recria mais seleções e jogos: as páginas da Copa e o `/ranking_copa` dependem só desse arquivo.
3. Confirmar que `quack_bet_2027_br.db` ainda não existe em produção.
4. Apagar do servidor, se ainda existirem, os arquivos removidos na #41: `commands/cartola.py`, `commands/aniversario_idol.py`, `src/cartola/`, `src/aniversario_idol/` e `src/utils/paginator.py`. O bot carrega todo `.py` de `commands/`: se um dos dois Cogs ficar sem os módulos de `src/`, a carga para, os comandos não sincronizam e os palpites não são postados nem fechados.
5. Enviar o código **sem** `data/`, `*.db` nem `backup_bancos/` (não há `.squarecloudignore`).
6. Ligar o bot.

**Depois de ligar:**
1. O log precisa ter "Schedule Sincronizado!!". Se não tiver e a lista "Comandos sincronizados:" não terminar com a linha de traços, um Cog falhou ao carregar: é o último nome da lista, e o erro aparece em seguida.
2. O log não pode ter `[bancos] AVISO`, `[temporadas] AVISO`, `[sincronizacao] AVISO` nem `[rotina_quack_bet] ERRO`.
3. Outros dois avisos podem aparecer (#28):
   - `[postagem] AVISO` é **esperado**: o jogo começa em até 5 dias e a ESPN ainda não confirmou o horário. Repete a cada `:00` até a confirmação.
   - `[espn] AVISO` **pede conferência**: a ESPN devolveu o mesmo confronto duas vezes, e o bot usou a data mais recente. Comparar na ESPN as duas partidas citadas no aviso com a data do confronto na página `/jogos` do site.
4. Rodar `/catalogar_jogos` duas vezes: 380 novos e depois 0. Como o bot também sincroniza sozinho às :00 e :30, o comando pode responder 0 já na primeira vez; o que vale é o total de 380 jogos em `/jogos`.
5. Conferir `/`, `/jogos` e o ranking em `/2026`.
6. Nos primeiros dias, acompanhar as linhas `[sincronizacao] jogo id=...` e fazer backup periódico de `quack_bet_2027_br.db` e do `.jsonl` dos [jogos adiados](#jogos-adiados-issue-29).

**Caminho de volta:** restaurar o código anterior **inteiro**, nunca só a constante `TEMPORADA_QUACK_BET`. Não apagar `quack_bet_2027_br.db`.

### 2. Jogos pendentes de 2026

- **4 jogos de 29/07/2026 com palpites encerrados e sem resultado** (status 2). Quando registrados, pagam pela regra de 2026 (200/150/100/50). Registrar ou descartar antes de fechar a temporada.
- **7 jogos cadastrados e nunca postados** (status 0, de 25/02 a 24/11). Ninguém palpitou neles, então não afetam pontos. Avaliar se devem ser apagados para não aparecerem no site.
- Os jogos de status 0 vencidos também geram o erro `erro JOGO 34/346335 ... Flamengo x Mirassol` no log a cada :00/:30, porque `processar_palpites` tenta ler uma mensagem que não existe.

**Solução adotada: status 4 (Arquivado).** O comando `/arquivar_jogo partida_id` (só cargo `quack mod`) encerra o jogo sem resultado: ele sai do fechamento de palpites, os palpites ficam guardados e ninguém pontua. O site mostra os arquivados no filtro de `/jogos` e num card com link. A ação **ainda não foi executada em produção**. Plano: fazer backup do `quack_bet_2026_br.db`, arquivar os 11 jogos e conferir cada status 4 com `/listar_jogos`. Não há comando para desarquivar: o único rastro do status anterior é o `print` de `arquivar_jogo` no log do bot.

### 3. Recálculo de 2026 em produção ✅

Concluído em 10/12/2026: banco renomeado (hoje `quack_bet_2026_br.db`) e pontos de 2026 recalculados com 200/150/100/50. O comando temporário `/recalcular_pontos` e a migração do nome foram removidos depois; a lógica está no histórico do git, se precisar recalcular de novo.

## Ideias em avaliação (não decididas)

### Esconder os palpites até o fechamento

Hoje os palpites são reações visíveis: quem palpita por último vê a contagem e pode escolher a opção menos votada de propósito. Proposta:
- botões `1️⃣/🇪/2️⃣` no lugar das reações;
- o palpite é gravado no banco na hora, com uma confirmação que só quem clicou vê, e pode ser trocado até o início do jogo;
- a distribuição só aparece no fechamento.

Outros ganhos: acaba com o palpite duplo, recusa palpites depois do início do jogo (hoje eles contam até o próximo ciclo de :00/:30) e grava o horário de cada palpite.

O que muda: views persistentes no bot, o fechamento passa a contar no banco, e o site passa a esconder os palpites de jogos abertos.

### Viés do "sempre mandante"

Em 2026, o mandante venceu 48% dos jogos. Em todas as regras de faixas testadas, quem palpitasse sempre no mandante terminaria em 1º. Isso vem do futebol, não da regra de pontos. Possibilidades: aceitar, ou dar menos pontos quando o resultado for a opção mais votada e muito popular. Acompanhar em 2027.

### Seletor de temporada no site

Com um banco por temporada, o site mostra só a atual. Um seletor (como o de campeonato) poderia abrir o banco arquivado de 2026 em modo somente leitura.

### Revisar a calibragem no meio de 2027

Repetir a análise "taxa de vitória × % de votos" por faixa no meio da temporada. Se o grupo passar a palpitar diferente, ajustar `FAIXAS_POR_TEMPORADA` para 2028.
