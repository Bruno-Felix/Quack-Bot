# Mostrar no site a tierlist de cada pessoa com marcações de acerto
- Data: 2026-12-27 · Issue: #48 · Branch: Bruno-Felix/mostrar-no-site-a-tierlist-de-cada-pessoa-com-ma
- Pedido: página "Votos" dentro de Projeção (só Brasileirão 2027), com a tierlist de cada pessoa e marcas de acerto (verde, amarelo e azul), opção `pessoa` no `/tierlist` e `SITE_URL` opcional para o link. Texto completo na issue #48.
- Rota: bot e site, com design (designer-site → dev-bot → dev-site → conferências → documentador → revisor → PR)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Worktree limpa, plugins iguais à tabela do README |
| Planejador (entrevista) | concluída | 2 rodadas, sem decisão em aberto |
| Planejador (plano) | concluída | Áreas: bot e site; precisa de design |
| Guardião de dados (plano) | concluída | LIBERADO COM CONDIÇÕES (7), sem autorização separada |
| ⛔ Aprovação do plano | concluída | Aprovado pelo usuário, com as 7 condições |
| Design (designer-site) | concluída | 1ª tentativa parou: as ferramentas `mcp__claude-artifacts__*` não estão disponíveis na sessão. A pedido do usuário, 3 opções geradas em HTML local por um agente geral, fora do projeto (`votos-opcao-{a,b,c}-48.html`, na pasta de visuais do chat do Orca) |
| ⛔ Escolha do design | concluída | Opção C (destaque e celular), escolhida pelo usuário |
| dev-bot | concluída | `marcas.py` (novo), `tierlist_banco.py` e `commands/quack_tierlist.py`; `SITE_URL` acrescentada ao `.env.example` pelo orquestrador |
| dev-site | concluída | Página "Votos" no design C, com link na Projeção de 2027 |
| Guardião de dados (diff) | concluída | LIBERADO; 7 condições cumpridas |
| Analista de qualidade | concluída | 3 sugestões baixas: Q1 e Q2 para aplicar, Q3 só listada |
| Testador | concluída | PASSOU, sem falhas |
| Correções, volta 1 de 2 (Q1 e Q2) | concluída | Aplicadas, com HTML e texto do embed iguais aos de antes |
| Testador e guardião após a volta 1 | concluída | PASSOU, sem falhas; LIBERADO, 7 condições cumpridas |
| Documentador | concluída | 6 arquivos atualizados; nenhuma pendência resolvida |
| Revisor | concluída | APROVADO, com 2 observações menores não aplicadas |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/49 |
| Pendências | concluída | 7 achados de gravidade baixa, todos documentados (6 arquivos novos e 1 complementado) |

## Decisões da entrevista
Rodada 1:

| Decisão | Escolha | Origem |
|---|---|---|
| Marca fixa se a votação fechar com times ainda sem jogar | Azul até todos os times terem jogado; amarelo depois (ajusta a regra da issue) | usuário |
| Quando um jogo conta como encerrado no fechamento | Começou pelo menos 2h30 antes do fechamento | usuário |
| Comparação entre as pessoas | Ranking com pessoa, acertos verdes e acertos da marca fixa; o nome abre a tierlist | usuário |
| Ordem do ranking (fechada na rodada 2) | Verde primeiro em todas as votações, marca fixa no desempate; sem verde ainda, vale o azul. Substitui a ideia inicial "amarelo, desempate o verde" | usuário |

Assumido na rodada 2, mostrado ao usuário, sem correção:
- Amarela se, no fechamento, todos os 20 times já tinham ao menos um jogo encerrado; senão azul, para sempre. Estreia adiada segura o amarelo e o verde.
- Placar de jogo já encerrado que chegar na sincronização seguinte ao fechamento ajusta a marca fixa; depois, novos jogos não a mudam.
- Colunas do ranking reordenáveis com um clique; a decisão define a ordem inicial e a posição mostrada.
- Empate nos dois placares divide a posição, em ordem alfabética.

Assumido na rodada 1, mostrado ao usuário, sem correção:
- Posição pelo critério da Projeção: pontos, vitórias, saldo, gols pró e ID do clube.
- Verde vale para todas as votações fechadas, sempre contra a tabela atual.
- Placar sobre 20 por tipo, sem somar; antes de o verde existir, a página avisa quando ele aparece.
- Endereços `/projecao/votos`, `/projecao/votos/{votação}` e `/projecao/votos/{votação}/{pessoa}`; sem votação, abre a última fechada; votação aberta ou inexistente, ou pessoa sem voto, dá 404 com mensagem clara.
- Entrada por link na Projeção de 2027; menu do topo e páginas de 2026 não mudam; sem rota nova em `/api`.
- Tierlist do servidor não é participante; quem saiu aparece como "Usuário desconhecido"; a página funciona sem jogos sincronizados.
- `/tierlist pessoa` é público e usa a última votação fechada; se a pessoa não votou nela, avisa, sem buscar votação antiga. Com `temporada:2026`, responde que só existe a partir de 2027.
## Plano aprovado
**Situação: aprovado pelo usuário em 2026-12-27, com as condições do guardião de dados.**

### Entendimento
Criar em Projeção, só para o Brasileirão 2027, a página "Votos": seletor de votação, ranking das pessoas e a tierlist da pessoa escolhida, com os times certos marcados. O `/tierlist` ganha a opção `pessoa`, com as mesmas marcas, o placar e o link da página. As marcas são calculadas na leitura, a partir dos votos, das tierlists e dos jogos já salvos. Uma única regra em `src/quack_tierlist/` atende o site e o bot. Nenhum banco muda.

### Regras
**Tier real**, pela posição na tabela: 1º–3º, 4º–8º, 9º–13º, 14º–18º e 19º–20º (`TAMANHOS_TIERS`).

| Marca | Acerta quando o tier do voto é igual a | Quando existe |
|---|---|---|
| 🟢 Verde | tier real na tabela atual | os 20 times têm ao menos um jogo com placar |
| 🟡 Amarelo | tier real na tabela do fechamento | os 20 times já tinham ao menos um jogo encerrado no fechamento |
| 🔵 Azul | tier da tierlist do servidor naquela votação | todos os outros casos |

- **Jogo encerrado no fechamento:** tem placar e começou pelo menos 2h30 antes de `fechada_em`.
- **Ranking:** verde primeiro e marca fixa (amarela ou azul) no desempate. Enquanto não houver verde, vale o azul. Quem empata nos dois divide a posição (1, 2, 2, 4), em ordem alfabética.

**Ajustes no texto da issue**

| Texto da issue | Passa a ser |
|---|---|
| Amarelo: "votação fechada com jogos já disputados" | Fechada depois que os 20 times já tinham um jogo encerrado |
| Azul: "votação fechada antes do primeiro jogo" | Fechada antes disso, inclusive no meio da primeira rodada |
| "Jogo em andamento no fechamento não conta" | Estimado por início + 2h30, porque o banco não guarda a hora do término |
| Amarelo e azul não mudam depois | Há exceções: um placar que chega na sincronização após o fechamento (pode até trocar azul por amarelo) e a correção de placar antigo, já aceita |

O critério "a primeira votação, fechada antes dos jogos, mostra azul e nunca amarelo" continua valendo.

### Decisões assumidas neste plano
- Nenhuma votação fechada: `/projecao/votos` responde 200 com um aviso.
- `SITE_URL` sem `http://` ou `https://` é tratada como ausente (sem link).

### Áreas afetadas: bot, site

### Bot (dev-bot, primeiro)
| Arquivo | Mudança |
|---|---|
| `src/quack_tierlist/marcas.py` (novo) | Funções puras, sem banco nem Discord, usadas pelo bot e pelo site: constantes (primeira temporada com votos = 2027, duração de 2h30), rótulos das marcas, tier da posição, jogos encerrados até um momento, tiers da tabela e marcas da votação |
| `src/quack_tierlist/tierlist_banco.py` | Duas leituras novas, sempre com `bancos.conectar_somente_leitura`: votações fechadas (`fechada_em` mais recente primeiro) e dados de uma votação fechada (votos, tiers do servidor e partidas). Erros como em `get_tierlist_atual`: arquivo ausente é "sem dados"; outro erro do SQLite é impresso e propagado |
| `commands/quack_tierlist.py` | Parâmetro opcional `pessoa` em `/tierlist`, embed com marcas, placar e legenda, e leitura de `SITE_URL` |

- **Tabela:** reaproveite `projecao.calcular_projecao(partidas, [])`, passando só os jogos que contam, e use `posicao`. Ela só devolve os clubes desses jogos; se não forem os 20 (`TOTAL_CLUBES`), a tabela não existe.
- **Resultado por pessoa:** `user_id`, tier e marcas de cada clube, acertos verdes (ou `None`), acertos fixos e posição. A votação informa a marca fixa e se há verde. A ordem alfabética do empate fica com o site, que tem os nomes.
- **Parâmetro:** use `discord.User`, que também aceita quem saiu do servidor (`discord.Member`, não).
- **Marcas no embed:** símbolo e texto, por exemplo `🟢 agora`, `🟡 no fechamento` e `🔵 igual ao servidor`. Só os círculos dependeriam da cor.
- **Link:** `{SITE_URL}/projecao/votos/{votação}/{pessoa}`, sem barra duplicada.
- **Sem `pessoa`:** o texto e o embed continuam idênticos aos atuais.

### Site (dev-site, depois do bot)
| Arquivo | Mudança |
|---|---|
| `src/site/consultas_projecao.py` | Monta os dados da página com `tierlist_banco` e `marcas`: votações do seletor, ranking e tierlist da pessoa por tier, com escudo (`montar_clube`) |
| `src/site/rotas.py` | Três rotas no laço de `criar_app`, antes de `/projecao/{clube_id}`, com `pagina_brasileirao`. Consultas em `asyncio.to_thread` e cache por temporada e votação. Nomes com `com_membros`, `pagina: "projecao"` e um indicador para o link em `pagina_projecao` |
| `src/site/templates/votos.html` (novo) | Seletor de votação, legenda, tierlist da pessoa (quando escolhida), ranking com `_ordenavel.html` e avisos |
| `src/site/templates/projecao.html` | Link para "Votos", só a partir de 2027, nos três estados da página (sem jogos, pré-temporada e normal) |
| `src/site/templates/_tierlist_estilo.html` (novo) | Estilos das faixas de tier, hoje dentro de `projecao.html`, para as duas páginas usarem sem duplicar |

- `/2026/projecao/votos...` responde 404 "Página não encontrada.".
- Aceite a votação só se o ID estiver na lista de votações fechadas, antes de consultar o banco. Isso evita erro com números enormes na URL.
- No ranking, use `data-posicao` com a ordem da linha, para manter a ordem alfabética nos empates.
- A coluna inicial é a verde. Sem verde, é a da marca fixa.
- O nome leva à tierlist da pessoa na votação, não a `/jogador/{id}` (o macro `pessoa` aponta para lá).

### Configuração (orquestrador)
`.env.example`: acrescentar `SITE_URL = ''`. O hook de escrita não deixa nenhum agente editar este arquivo.

### Documentação (documentador)
| Arquivo | Mudança |
|---|---|
| `.claude/rules/quack_tierlist.md` | Regras das marcas e do ranking, `/tierlist [temporada] [pessoa]`, `marcas.py`, exceções da marca fixa e `votos.html` no `paths:` |
| `.claude/rules/site.md` | Rotas, 404, cache e novos templates; `marcas.py` e `tierlist_banco.py` no `paths:` |
| `.claude/rules/arquitetura.md` | `SITE_URL` na tabela de variáveis |
| `docs/como_testar.md` | `/projecao/votos` na lista de páginas do script |
| `README.md` e `CLAUDE.md` | Opção `pessoa` e página "Votos", onde a tierlist e o site são citados |

### Banco, comandos e tarefas
- **Nenhuma alteração de dados.** Sem mudança de schema, migração, recálculo nem escrita. São lidas `votacoes`, `votos`, `tierlists` e `partidas` de `quack_bet_2027_br_tierlist.db`, em modo somente leitura.
- `/tierlist [temporada] [pessoa]`: opção nova. Nenhum comando novo e nenhuma mudança em `src/schedule.py`.

### Precisa de site: sim
Página nova "Votos" e link na Projeção de 2027. O design deve definir o fundo verde do acerto atual, a borda amarela ou azul da marca fixa, as duas juntas, um símbolo ou texto que dispense a cor, a legenda, os estados vazios e o celular.

### Como verificar
Use a cópia temporária de `docs/como_testar.md`, sem importar `main.py`. O banco de 2027 não existe na worktree: na cópia, o Cog o cria vazio, e o teste insere votações, votos e jogos fictícios.

| Critério de aceitação | Verificação |
|---|---|
| Só 2027; Projeção de 2026 igual | `/2026/projecao/votos` dá 404. O HTML de `/2026/projecao` não tem o link, e o conteúdo e o visual são os de antes |
| Só votações fechadas | Com uma aberta e uma fechada, a aberta não aparece no seletor, dá 404 pelo link e não é usada em `/tierlist pessoa` |
| Primeira votação azul | Sem jogos, e também com só parte dos times tendo jogado: azul, sem amarelo |
| Verde acompanha; fixa não muda | Com os 20 times tendo jogado antes do fechamento, há amarelo. Somar jogos posteriores muda o verde e mantém o amarelo |
| Jogo em andamento não conta | Início 2h29 antes do fechamento não conta; 2h30 antes conta |
| Tier real | Conferir as posições 3/4, 8/9, 13/14 e 18/19 |
| Sem depender da cor | Texto ou símbolo por marca no HTML e no embed; conferir captura em tons de cinza |
| Link direto | Abrir `/projecao/votos/{votação}/{pessoa}` sem passar por outra página |
| Quem não votou; sem `SITE_URL` | Chamar o callback de `/tierlist` com uma interação falsa: aviso claro, e embed sem link quando a variável está vazia ou inválida |
| `/tierlist` sem pessoa igual | Comparar título, descrição e campos com os da versão anterior, ignorando a cor, que é sorteada |
| Celular | Capturas em 375 px e desktop, em tema claro e escuro, sem rolagem lateral da página |
| Nenhum banco alterado | Hashes de `data/` do projeto iguais antes e depois; na cópia, o hash do banco de 2027 não muda ao abrir as páginas e usar `/tierlist pessoa` |

Conferir também o ranking (desempate, posição dividida, ordem sem verde), a página sem votação fechada, um ID de votação enorme (404) e um usuário desconhecido.

**Só no Discord, depois do deploy:** a opção `pessoa` no menu do comando e o link clicável.

### Riscos
- **Placar tardio:** se a ESPN atrasar o placar de um jogo já encerrado, a marca fixa pode mudar depois do fechamento.
- **Estreia adiada:** um único time sem jogar segura o verde de todos e mantém azuis, para sempre, as votações fechadas nesse período.
- **Margem de 2h30:** um jogo que atrase muito pode contar antes de terminar, e um recém-encerrado pode ficar fora.
- **Jogo duplicado:** se a ESPN trocar o ID de um jogo, ele pode contar duas vezes e alterar o verde e o amarelo. Já está em `docs/pendencias/jogos-duplicados-se-espn-trocar-id.md`.
- **Estilos movidos:** mexer no CSS de `projecao.html` pode afetar a Projeção de 2026. Por isso há a comparação visual.
- **Privacidade:** o site não tem login, então quem tiver o link vê os votos fechados. Eles já são postados no Discord.
- **Deploy:** `SITE_URL` precisa ser preenchida à mão no `.env` da produção.

## Impacto nos dados
**Veredito do guardião (plano): LIBERADO COM CONDIÇÕES.** Só leitura de `quack_bet_2027_br_tierlist.db`; nenhum outro banco é tocado. Sem backup nem migração.

Condições:
1. Não usar `get_db_connection` nas leituras novas: para a temporada ativa ela abre em leitura e escrita e cria o arquivo. Usar `_banco_existe` e depois `bancos.conectar_somente_leitura`, com `close()` em `finally`.
2. Filtrar a votação fechada dentro da própria leitura (`id`, `temporada` e `status = 'fechada'` no SQL), devolvendo "sem dados" nos outros casos. A checagem na rota continua.
3. Recusar 2026 antes de abrir o banco, no site e em `/tierlist temporada:2026 pessoa:...`.
4. Tratar `/tierlist` com `pessoa` antes de `get_votacao_aberta()`, que abre o banco ativo em leitura e escrita.
5. Ler tudo e fechar a conexão antes de calcular.
6. Comparar `user_id` como texto (`str(pessoa.id)`), porque a coluna é `TEXT`.
7. Testar só na cópia temporária e comparar os hashes de `data/`.

Precisa de autorização explícita: nada. Avisado ao usuário: a marca fixa não fica gravada, e um jogo interrompido e concluído dias depois, com a data original, também entra na tabela do fechamento.

## Design escolhido
**Opção C: destaque e celular.** Arquivo local, não publicado: `C:\Users\bruno\AppData\Roaming\orca\chat-scratch\780ab0d44969871c9b894b941f6e7596\votos-opcao-c-48.html` (gerador e capturas em `_fonte-48`, na mesma pasta).

A pessoa abre a tela, com o placar em duas placas que usam as próprias marcas. Times em peças grandes, com a marca escrita. Ranking em blocos com 20 pontos. Na Projeção, um cartão de chamada leva a "Votos". Escudos com iniciais são provisórios: a tela real usa os escudos do site.

Notas para o dev-site:
- Reaproveitar `.card`, `.card-topo`, `.nota`, `.seletor`, `.hero`, `.botao`, os macros `escudo` e `avatar`, 👑/🥈/🥉 do `ranking.html` e `_ordenavel.html` sem mudança. Não usar o macro `pessoa` (leva a `/jogador`).
- Classes das marcas: `.voto` com `.agora`, `.fech` ou `.serv`; `.sinal` (SVG embutido: ✓ verde, bandeira amarelo, = azul); `.so-leitor`; `.leg`; `.aviso`; `tr.escolhida`.
- Classes da C: `.ficha`, `.placa`, `.fileira`, `.peca`, `.pontos`, `.votacoes` e `.chamada`.
- Fundo verde: `color-mix` de 20% de `--acerto` sobre `--card`.
- Trocar `@container site` por `@media` e tirar o prefixo `.site`.
- Sem verde, a C esconde a coluna "Agora".
- Times em ordem alfabética dentro do tier.
- A tabela vira blocos por CSS: acrescentar os atributos `role` para leitores de tela.

## Qualidade (aplicadas / só listadas)
- **Q1 (aplicar):** definir `verde` e `fixa` uma só vez em `votos.html`.
- **Q2 (aplicar):** montar a ressalva do verde em `explicacoes`, sem depender do índice da legenda, em `commands/quack_tierlist.py`.
- **Q3 (só listar):** usar uma única chave de ordem alfabética no bot e no site (`chave_alfabetica` em `src/utils/texto.py`), porque `_chave_nome`, em `consultas_projecao.py`, repete o corpo de `chave_nome_clube`. Mexe em código que já existia.

## Arquivos alterados
- Bot: `src/quack_tierlist/marcas.py` (novo), `src/quack_tierlist/tierlist_banco.py`, `commands/quack_tierlist.py`
- Site: `src/site/consultas_projecao.py`, `src/site/rotas.py`, `src/site/templates/votos.html` (novo), `src/site/templates/_tierlist_estilo.html` (novo), `src/site/templates/projecao.html`
- Configuração: `.env.example` (`SITE_URL`)
- Documentação: `.claude/rules/quack_tierlist.md`, `.claude/rules/site.md`, `.claude/rules/arquitetura.md`, `docs/como_testar.md`, `README.md`, `CLAUDE.md`

Diferenças do design C, decididas pelo dev-site:
- Trocar de votação na tela da pessoa mantém a pessoa se ela votou na outra; senão abre o ranking.
- Sem foto, o avatar é um círculo vazio, sem inicial.
- Sem verde, a coluna "Agora" não é gerada.
- Ajustes em telas intermediárias (até 820 px; nome com no mínimo 220 px no ranking).
- Frases completas nas marcas e "sem acerto" para leitor de tela; seletor em `div role="group"`.
- A lista de votações fechadas fica fora do cache, para o link postado logo após o fechamento não dar 404.

## Testes
**1ª rodada: PASSOU, sem falhas.** Em cópias temporárias, com os resultados esperados calculados sem `marcas.py`.
- Todos os critérios de aceitação verificáveis sem o Discord passaram, inclusive limites de 2h30, tiers nas posições de corte, só votações fechadas, 404 e celular (320 a 1280 px).
- Projeção de 2026: capturas antes e depois idênticas byte a byte.
- `/tierlist` sem `pessoa` idêntico ao de `HEAD` em 4 estados do banco.
- Placar que chega depois do fechamento troca azul por amarelo, como previsto.
- Erros do SQLite são impressos e propagados (site responde 500); arquivo ausente vira "sem dados" e não é criado.
- Script completo de `docs/como_testar.md`: PASSOU (12 Cogs, 20 comandos slash).
- Hashes de `data/` iguais antes e depois.

**2ª rodada, após a volta 1: PASSOU, sem falhas.** Repetidos sintaxe, regras, rotas, cache, `/tierlist` com e sem `pessoa`, texto exato do embed com e sem verde, HTML da Projeção de 2026, script de `docs/como_testar.md` e página "Votos" nos estados vazio, amarelo e azul (1280 e 375 px). Não repetidos: capturas da Projeção de 2026, cliques de ordenação, tons de cinza e larguras intermediárias.

**Não testado:** no Discord, o menu da opção `pessoa`, a aparência do embed, o link clicável e a escolha de quem saiu do servidor; `SITE_URL` e dados reais em produção; leitor de tela e celular físico.

## Revisão
**APROVADO**, sem problema bloqueante. Revisão por leitura; o comportamento em execução se apoia nas duas rodadas do testador. As duas observações menores estão abaixo, como achados.

## Fora do escopo

### O aviso sem verde supõe sempre a marca azul
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/templates/votos.html`, bloco `{% if not votos.tem_verde %}`

**O que acontece:** o aviso diz que o ranking segue "os times iguais à tierlist do servidor", o que só vale com a marca azul.
**Quando acontece:** se a votação for amarela e o verde sumir depois. Exige dado anormal, como um placar apagado pela ESPN ou um 21º clube na tabela.
**Impacto:** o texto contradiz a coluna mostrada na página.
**Sugestão:** montar o texto pela marca fixa da votação.
- Etapa: revisor
- Destino: documentada em docs/pendencias/votos-aviso-sem-verde-supoe-marca-azul.md

### O nome da pessoa entra sem escape no título do embed
- Tipo: bug
- Gravidade: baixa
- Onde: `commands/quack_tierlist.py`, `embed_marcas`

**O que acontece:** o título usa `display_name` sem `escape_markdown`, enquanto o aviso de quem não votou usa.
**Quando acontece:** quando o nome tem `*` ou `_`. Identificado pela leitura do código, sem conferir no Discord.
**Impacto:** só aparência: o nome pode sair formatado.
**Sugestão:** usar `discord.utils.escape_markdown` também no título.
- Etapa: revisor
- Destino: documentada em docs/pendencias/tierlist-pessoa-titulo-sem-escape.md

### Um número enorme no link de um jogo causa erro interno no site
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/rotas.py`, `dados_jogo`, com `consultas.get_jogo`

**O que acontece:** `parse_int` aceita números de qualquer tamanho, e o SQLite recusa os maiores que 64 bits com `OverflowError`. Confirmado pelo planejador chamando `consultas.get_jogo(2026, 10**30)`.
**Quando acontece:** Ao abrir `/2026/jogo/` ou `/api/2026/jogo/` com um número de cerca de 20 dígitos ou mais. Em 2027, vale quando o banco do Quack Bet existir. `/copa/jogo/` usa a mesma conversão, mas não foi testado.
**Impacto:** A pessoa deve receber um erro 500 em texto puro, em vez de "Jogo não encontrado.". O bot continua funcionando.
**Sugestão:** Tratar como inexistente um ID fora do limite do SQLite, em `parse_int` ou antes da consulta.
- Etapa: planejador
- Destino: documentada em docs/pendencias/site-numero-enorme-no-link-do-jogo.md

### A Projeção trata qualquer erro do banco como "sem jogos"
- Tipo: risco
- Gravidade: baixa
- Onde: `src/site/consultas_projecao.py`, `get_projecao`

**O que acontece:** os dois `except sqlite3.OperationalError` devolvem `None` sem registrar nada. O comentário diz que o caso é banco sem tabelas, mas o mesmo erro cobre banco travado ou coluna ausente.
**Quando acontece:** quando a leitura falha com `OperationalError`, por exemplo se o banco ficar travado além do tempo de espera do SQLite. Identificado pela leitura do código, sem reproduzir.
**Impacto:** a página mostra o estado sem jogos e a API responde 404, mesmo com os dados intactos, e o log não indica a falha. Dura só aquele acesso, porque esse resultado não fica em cache. A página "Votos" vai se comportar diferente, porque o plano imprime e propaga o erro.
**Sugestão:** devolver `None` só quando o arquivo não existe, como em `get_tierlist_atual`, e imprimir e propagar os demais erros.
- Etapa: guardiao-dados (plano)
- Destino: documentada em docs/pendencias/projecao-trata-erro-do-banco-como-sem-jogos.md

### Uma falha num slash command deixa o Discord sem resposta
- Tipo: melhoria
- Gravidade: baixa
- Onde: `commands/quack_tierlist.py`, comando `tierlist`; não há tratador geral de erros de `app_commands` no projeto (só `/arquivar_jogo` tem um)

**O que acontece:** depois do `defer()`, uma exceção vai só para o log, e a pessoa não recebe mensagem.
**Quando acontece:** por exemplo, se a leitura do banco da tierlist falhar. Identificado pela leitura do código, sem reproduzir. Vale para `/tierlist` com e sem `pessoa`.
**Impacto:** quem usou o comando fica sem saber que falhou.
**Sugestão:** um tratador geral em `bot.tree` que responda com um aviso.
- Etapa: dev-bot
- Destino: documentada em docs/pendencias/tierlist-comandos-sem-tratamento-de-erro.md (já existia, complementada)

### O CSS do menu do topo vale para qualquer `<nav>` do site
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/site/templates/base.html`, seletores `nav` e `nav a`

**O que acontece:** os estilos do menu principal usam o elemento `nav` sem classe.
**Quando acontece:** quando uma página usa outro `<nav>` no conteúdo. No celular, ele ganha margem negativa e borda do menu do topo.
**Impacto:** quem for mexer no site; hoje nenhuma página é afetada.
**Sugestão:** limitar os seletores a `.topo nav`.
- Etapa: dev-site
- Destino: documentada em docs/pendencias/site-css-do-menu-vale-para-qualquer-nav.md

### O script de teste mostra acentos quebrados no Windows
- Tipo: documentação
- Gravidade: baixa
- Onde: `docs/como_testar.md`, função `testar_em_copia`

**O que acontece:** a linha "Cópia:" sai com o acento quebrado. O script define `PYTHONUTF8=1` só para o processo filho.
**Quando acontece:** ao rodar o script no Windows com a saída redirecionada.
**Impacto:** só a leitura do log de quem testa.
**Sugestão:** documentar a execução com `PYTHONUTF8=1` ou reconfigurar a saída no início do script.
- Etapa: testador
- Destino: documentada em docs/pendencias/script-de-teste-com-acentos-quebrados.md
