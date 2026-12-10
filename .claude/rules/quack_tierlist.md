---
paths:
    - 'commands/quack_tierlist.py'
    - 'src/quack_tierlist/**'
    - 'src/site/consultas_projecao.py'
    - 'src/site/templates/projecao.html'
    - 'src/site/templates/projecao_clube.html'
    - 'src/data/times_br.json'
---

# Quack Tierlist (projeção do Brasileirão)

**Arquivo:** `commands/quack_tierlist.py` (Cog `QuackTierlist`)
**Lógica/dados:** `src/quack_tierlist/projecao.py` (regras, consenso, projeção; funções puras), `src/quack_tierlist/tierlist_banco.py` (banco), `src/quack_tierlist/endpoints_partidas.py` (API do Cartola) · banco `quack_tierlist.db`
**Site:** páginas `/projecao` e `/projecao/{clube_id}` (ver [site.md](site.md))

No início do Brasileirão e a cada 10 rodadas, os membros distribuem os 20 times em tiers. A média dos votos forma a **tierlist do servidor**, e uma regra de pontos por partida dá a **projeção** de cada time, comparada com os pontos reais.

## Regras

**Tiers fixos:** 3-5-5-5-2 (`TAMANHOS_TIERS`), com os nomes de `NOMES_TIERS`: Briga pelo título, Libertadores, Meio de tabela, Briga p/ não cair, Lanternas.

**Pontos previstos por partida** (`pontos_previstos(tier_casa, tier_visitante)`), pela distância entre os tiers:

| Distância | Resultado previsto |
|---|---|
| 0 (mesmo tier) | empate, 1 ponto para cada |
| 1 ou 2 | vence o mandante (3 x 0) |
| 2, tier 1 x tier 3 (exceção) | o tier 1 vence em casa e empata fora |
| 3 ou 4 | vence o melhor (menor tier), em casa ou fora |

A regra foi escolhida com os dados do Brasileirão 2026, usando a tierlist 3-5-5-5-2 montada a partir da tabela final. Sem a exceção, o erro médio é de 2,7 pontos por time (projeção 76 / 59 / 53 / 44 / 32 por tier). Com a exceção, sobe para 2,8 (81 / 59 / 47 / 44 / 32), contra a média real de 76 / 58 / 50 / 43 / 29. A exceção foi adotada para evitar a "derrota prevista" do tier 1 fora de casa contra o tier 3. Aplicar a mesma exceção a todos os tiers (tier 2 x 4, tier 3 x 5) foi testado e descartado: erro médio de 5,8. Também foram testadas regras otimizadas (gerais por distância, com exceções e uma regra por par de tiers, até 2,35 de erro em 2026), mas no teste fora da amostra (escolher a regra num turno e medir no outro) todas erraram mais que a atual, então ficou a atual.

**Consenso** (`calcular_consenso`): média do tier de cada clube nos votos, ordenada da menor para a maior. Desempate: mais votos no tier 1, depois no 2, e assim por diante, e por fim o nome. A lista ordenada é fatiada em 3-5-5-5-2. Clube sem voto vai para o fim.

**Qual tierlist vale** (`tierlist_vigente`): jogo disputado usa a última tierlist fechada até a data do jogo (jogos anteriores à primeira tierlist usam a primeira). Jogo futuro usa a tierlist mais recente.

**Medidas de cada clube** (`calcular_projecao`):

| Medida | Cálculo |
|---|---|
| Realizado | pontos reais (3/1/0) nos jogos com placar |
| Projetado até agora | soma dos pontos previstos nos jogos disputados |
| Diferença | realizado − projetado até agora |
| Projeção final | realizado + pontos previstos nos jogos que faltam |
| Simulação final | realizado ÷ jogos disputados × total de jogos (aproveitamento atual estendido) |
| Posição | real: pontos, vitórias, saldo, gols pró. Projetada e simulada: pelo valor; empate segue a posição real |

Sem tierlist fechada, as medidas de projeção ficam `None`; realizado e simulação continuam calculados.

**Calendário incompleto** (`completar_calendario`): o Brasileirão é turno e returno, então cada clube recebe cada adversário uma vez. Antes de calcular, os confrontos (casa, fora) que ainda não estão em `partidas` entram como jogos futuros "a definir" (`partida_id`, `rodada` e `partida_data` = `None`, `a_definir: true`, no fim da lista do clube). Assim a projeção final e a simulação valem para os 38 jogos mesmo que o Cartola só publique a rodada atual. Quando a rodada é publicada, o jogo real entra na sincronização e o virtual deixa de ser gerado.

## Jogos (sincronização com o Cartola)

`endpoints_partidas.get_todas_partidas()` lê `mercado/status` (temporada) e `partidas/{rodada}` de 1 a 38. Inclui os jogos adiados, que a API marca como `valida: false`, mas que têm placar e contam na tabela. Um jogo é "disputado" quando tem `placar_oficial_mandante` e `placar_oficial_visitante`.

`tierlist_banco.salvar_partidas` faz upsert por `partida_id`, atualizando data e placar. Roda:
- a cada hora, aos `:15`, pelo agendador (`QuackTierlist.sincronizar_partidas`, que só imprime os erros);
- em `/tierlist_sincronizar`;
- em `/tierlist_abrir`, se o banco ainda não tem jogos.

Os jogos não vêm da tabela `jogos` do Quack Bet, que só tem a rodada atual e depende do `/registrar_resultado`.

## Comandos

| Comando | Quem | Fluxo |
|---|---|---|
| `/tierlist_votar` | todos | Mensagem privada passo a passo: um menu por tier com os clubes que sobraram (`min_values = max_values` = tamanho do tier). O tier 5 é completado sozinho. Botões Voltar, Recomeçar e Confirmar voto. Confirmar valida (`validar_tiers`) e grava, substituindo o voto anterior do usuário na mesma votação. Só quem abriu a view pode usá-la; timeout de 10 min. Exige votação aberta e exatamente 20 clubes na temporada |
| `/tierlist` | todos | Embed com a última tierlist fechada (escudo, nome, média) e aviso se há votação aberta |
| `/tierlist_abrir [rodada]` | admin | Abre a votação (só uma aberta por vez). `rodada` padrão = rodada seguinte à última com jogo disputado. Responde com um embed e o repete no canal `ESPORTES_CHANNEL_ID`, se for outro canal |
| `/tierlist_fechar` | admin | Calcula o consenso, grava em `tierlists` e marca a votação como fechada (`fechada_em` = agora). Sem votos, a votação continua aberta |
| `/tierlist_sincronizar` | admin | Sincroniza os jogos e responde com o total |

## Banco `quack_tierlist.db`

| Tabela | Colunas |
|---|---|
| `partidas` | `partida_id` (PK), `temporada`, `rodada`, `partida_data`, `clube_casa_id`, `clube_visitante_id`, `placar_casa`, `placar_visitante`, `atualizado_em` |
| `votacoes` | `id`, `temporada`, `rodada_referencia`, `aberta_em`, `fechada_em`, `status` (`aberta`/`fechada`) |
| `votos` | `votacao_id`, `user_id`, `clube_id`, `tier`, `votado_em` (PK: votação, usuário, clube) |
| `tierlists` | `votacao_id`, `clube_id`, `tier`, `media`, `posicao` (consenso congelado no fechamento) |

Schema criado no `__init__` do Cog (`setup_tierlist_database`). Datas em `YYYY-MM-DD HH:MM:SS`, horário de Brasília.

## Site

**Leituras** (`consultas_projecao.gerar_leituras`): frases automáticas na página do clube, calculadas só com os jogos disputados (HTML montado com `markupsafe.Markup`, nomes escapados):

| Leitura | Conteúdo | Quando aparece |
|---|---|---|
| Resumo | realizado x projetado até agora, para o tier do clube | com tierlist |
| Por tier do adversário | tier com maior saldo positivo e com maior saldo negativo (real − previsto) | com tierlist |
| Casa x fora | real x previsto em cada mando | com tierlist |
| Surpresas | vitórias com derrota prevista (com link do adversário) | com tierlist |
| Tropeços | derrotas com vitória prevista | com tierlist |
| Fase recente | últimos 5 jogos (sequência V/E/D, real x previsto) | com tierlist e 3+ jogos |
| Melhor e pior momento | pico e vale da diferença acumulada, com jogo e data | com tierlist e 2+ jogos |
| Acerto da regra | jogos com resultado igual ao previsto, e a média de todos os clubes (`acerto_medio_regra`) | com tierlist |
| Projeção x simulação | simulação (aproveitamento, pontos, posição) x projeção final e a diferença entre elas; temporada encerrada → aviso de que já são iguais ao realizado | sempre que há jogos |

Sem jogos disputados, não há leituras e o card não aparece.

`consultas_projecao.get_projecao()` lê o banco em modo somente leitura e devolve `None` se ele não existe ou não tem jogos. `montar_grafico(clube)` gera as séries do gráfico: eixo com os jogos disputados (por data) e depois os que faltam. Realizado e projetado vão até o último jogo disputado, e projeção final e simulação final partem dele até o fim. Detalhes das páginas em [site.md](site.md).

---

## Pontos de atenção

1. **Comandos de admin sem checagem de permissão**, como os outros do bot.
2. **Temporada nova:** clubes promovidos precisam estar em `src/data/times_br.json` (nome e emoji). Sem isso, aparecem como "Clube {id}", sem escudo no site e sem emoji no menu de votação.
3. **Temporada = maior `temporada` em `partidas`.** Votação aberta antes da virada continua presa à temporada em que foi aberta.
4. **Sincronização faz 39 requisições à API do Cartola por hora.** Se a API mudar `partida_id` de um jogo, ele fica duplicado em `partidas` (o antigo não é apagado).
5. **Votação fechada vale a partir do fechamento:** jogos entre a abertura e o fechamento ainda usam a tierlist anterior.
6. **Votação de teste local:** o `quack_tierlist.db` local tem uma votação com `user_id = 'teste'`, criada com a tierlist 3-5-5-5-2 de 2026 e `fechada_em` ajustado para `2026-01-01`. Ela não existe em produção.
