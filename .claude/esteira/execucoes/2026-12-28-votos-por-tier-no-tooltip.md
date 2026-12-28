# Mostrar os votos por tier ao clicar nos times da tierlist
- Data: 2026-12-28 · Issue: #50 · Branch: Bruno-Felix/mostrar-os-votos-por-tier-ao-passar-o-mouse-nos
- Pedido original: tooltip com os votos por tier ao passar o mouse nos times da tierlist (`/projecao` e `/2026/projecao`), sem a média ao lado do nome e sem o texto do rodapé.
- Pedido atual (mudado pelo usuário na etapa de design): **modal** aberto ao clicar no time, no estilo da opção B, com a lista de quem votou em cada tier; na página do time, um resumo com "Ver detalhes", que abre o mesmo modal.
- Rota: site, com design (protótipo → `dev-site` → conferências → `documentador` → `revisor` → PR); sem `dev-bot`

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Branch da worktree do Orca, limpa e em dia com a `develop`; plugins iguais à tabela |
| Planejador e entrevista (tooltip) | concluída | Substituídos pela mudança de rumo |
| Guardião de dados (plano do tooltip) | concluída | LIBERADO COM CONDIÇÕES |
| ⛔ Plano do tooltip | concluída | Aprovado e depois substituído |
| Designer do site | concluída | `mcp__claude-artifacts__*` indisponíveis; o designer especificou 3 opções e um agente geral as gerou em HTML local, fora do projeto (`votos-tier-opcao-{a,b,c}-50.html`, na pasta de visuais do chat do Orca), como na #48 |
| ⛔ Design (3 opções) | concluída | Base na opção B, com mudanças de comportamento: voltou ao planejamento |
| Replanejamento e entrevista | concluída | 1 rodada, 3 perguntas respondidas |
| Guardião de dados (plano novo) | concluída | LIBERADO COM CONDIÇÕES |
| ⛔ Plano novo e dados | concluída | Aprovado pelo usuário em 2026-12-28 |
| Atualizar a issue #50 | concluída | Título e texto novos, autorizados pelo usuário |
| Protótipo do modal e do resumo | concluída | `votos-time-modal-50.html`, na pasta de visuais do chat do Orca |
| ⛔ Design do modal e do resumo | concluída | Aprovado pelo usuário em 2026-12-28 |
| Dev do site | concluída | Modal e resumo implementados; navegador não testado pelo dev |
| Guardião de dados (diff) | concluída | APROVADO: as 11 condições atendidas, nenhuma alteração de dados |
| Analista de qualidade | concluída | 3 sugestões, todas a aplicar |
| Testador | concluída | APROVADO, com um defeito visual baixo (nome quebrado no cabeçalho a 360 px) |
| Correções (volta 1 de 2) | concluída | Defeito visual, Q1 a Q3 e log do guardião aplicados |
| Repetir testador e guardião | concluída | Os dois APROVADOS, sem falhas |
| Documentador | concluída | `site.md`, `quack_tierlist.md`, `CLAUDE.md` e `README.md`; nenhuma pendência resolvida |
| Revisor | concluída | APROVADO, sem problemas |
| PR | concluída | #53, para a `develop`, com `Closes #50` |
| Pendências | concluída | 1 virou task (#54); 8 documentadas em `docs/pendencias/` |
| Merge da `develop` na branch | concluída | O PR #52 (#51, times no tier) entrou durante a execução e gerou conflito em 5 arquivos. Resolvido com OK do usuário, mantendo as duas tasks; guardião, testador e revisor APROVARAM o resultado |

## Decisões da entrevista
| Decisão | Escolha | Origem |
|---|---|---|
| Formato | Modal aberto ao clicar no time, no estilo da opção B, com a lista de quem votou em cada tier abaixo do placar | usuário |
| Página do time | Só um resumo: média, posição na tierlist, situação, "Votação da rodada 1 · 10 votantes" e "Ver detalhes", que abre o mesmo modal | usuário |
| Lugar correto, acima ou abaixo | Pelo tier: tier da tierlist x tier da posição atual na tabela, a mesma regra do verde da página "Votos" | usuário |
| Antes de os 20 times jogarem | Aviso no lugar da situação | usuário |
| `/2026` | O mesmo modal, sem a lista de pessoas | usuário |
| Explicação do empate | Regra curta sempre; frase só no empate de média com time de outro tier, dizendo se foi pelos votos ou pelo nome | usuário |
| Vários empatados | A frase cita só o mais próximo na ordem | assumida |
| "Acima" e "abaixo" | Time melhor ou pior na tabela do que na tierlist | assumida |
| Dados exibidos | Última votação fechada; média (2 casas) e posição gravadas no fechamento | assumida |
| Time sem votos | 0 nos 5 tiers e "sem votos" no lugar da média | assumida |
| Caminho para a página do time | Botão "Ver página do time" no modal aberto pela tierlist; a tabela mantém os links | assumida |
| Nova aba e sem JavaScript | O time continua sendo um link para a página dele; sem JavaScript, "Ver detalhes" fica oculto | assumida |
| Nomes | Do Discord, com avatar, em ordem alfabética, com link para o voto da pessoa em "Votos"; quem saiu é "Usuário desconhecido" | assumida |
| Tier sem votos | Não aparece na lista de quem votou (o 0 continua no placar); time sem nenhum voto não tem a seção | usuário, ao aprovar o design |
| API | Quantidades, posição e resumo; nunca nomes nem IDs de quem votou | assumida |
| Fechar o modal | X, Esc ou clique fora; o foco volta a quem abriu | assumida |
| Celular | O modal cabe na tela e rola por dentro | assumida |
| Endereço | Sem link próprio nem entrada no histórico | assumida |
| Sem tierlist fechada | O resumo não aparece | assumida |
| Discord e página "Votos" | Não mudam | assumida |

## Plano aprovado
Aprovado pelo usuário em 2026-12-28, com as condições do guardião. Área: só site.

| Arquivo | Mudança |
|---|---|
| `src/site/consultas_projecao.py` | `get_projecao`: contar os votos da votação exibida por time e tier. A tierlist ganha `votacao_id`; cada time mantém os campos atuais e ganha os 5 totais, o número de votos, a posição, o empate e a situação |
| `src/site/consultas_projecao.py` | Função pura do empate: rival mais próximo de outro tier e motivo do desempate |
| `src/site/consultas_projecao.py` | Situação: tier da tierlist x `marcas.tiers_da_tabela(partidas)`; certo, acima, abaixo ou `None` |
| `src/site/consultas_projecao.py` | Função pura que agrupa as pessoas por time e tier, em ordem alfabética com `_chave_nome` |
| `src/site/rotas.py` | `pagina_projecao` e `pagina_projecao_clube`: a partir de 2027, obter as pessoas por `dados_votos` e passá-las só ao template, fora de `dados_projecao` |
| `src/site/rotas.py` | `dados_projecao_clube`: acrescentar `resumo_tierlist` (média, posição, situação, rodada e votantes), ou `None` |
| `src/site/templates/_votos_time.html` (novo) | Macro do conteúdo do modal, `<dialog>` único, estilo e script, usados pelas duas páginas |
| `src/site/templates/projecao.html` | Remover a média e o rodapé; ligar cada time ao modal, mantendo o `href` |
| `src/site/templates/projecao_clube.html` | Resumo da tierlist e botão "Ver detalhes" |
| `src/site/templates/_tierlist_estilo.html` | Remover `.chip-clube small`, sem uso |

`marcas.py`, `tierlist_banco.py` e a página "Votos" não mudam.

**Dados do modal:** um `<template>` por time (20 na tierlist, 1 na página do time), copiado pelo script para o `<dialog>`; imagens só carregam ao abrir. O script intercepta só clique simples e Enter; Ctrl, Cmd, Shift e botão do meio seguem o link. `showModal()` cuida do foco e do Esc; o título é o nome acessível. Nomes passam pelo `autoescape` do Jinja; nada de HTML montado com texto nem `| safe`.

**Reaproveitar de "Votos":** `dados_votos`, `get_membro`, macro `avatar`, endereço `/projecao/votos/{votação}/{pessoa}` e `tiers_da_tabela`. As marcas de cada pessoa não aparecem no modal.

**Textos (a ajustar no design):**
- Posição: "10º de 20 na tierlist"
- Regra: "Ordem pela média, em 3-5-5-5-2 vagas. No empate, vale ter mais votos nos tiers melhores."
- À frente: "Empate na média com São Paulo. Fica à frente por ter mais votos no Tier 1."
- Atrás: "Empate na média com Athletico-PR. Fica atrás por ter menos votos no Tier 1."
- Pelo nome: "Empate na média e nos votos com Chapecoense. A ordem alfabética decidiu."
- Sem votos: "Sem votos: fica no fim da ordem."
- Lista: "Quem votou em cada tier"; tier vazio não aparece
- Votação: "Votação da rodada 1 · 10 votantes" ("1 votante"; sem rodada gravada, só "Votação")
- Situação: "No lugar certo: Tier 3 na tierlist e na tabela." / "Acima do previsto: Tier 3 na tierlist, Tier 2 na tabela." / "Abaixo do previsto: Tier 3 na tierlist, Tier 4 na tabela."
- Aviso: "A comparação aparece quando os 20 times tiverem jogado."
- Botões: "Ver detalhes", "Ver página do time" e "Fechar" (nome acessível do X)

**API:** nenhum campo atual sai. `/api/projecao`: `votacao_id` na tierlist e, por time, totais, número de votos, posição, empate e situação. `/api/projecao/{clube_id}`: `resumo_tierlist`.

**Docs:** `site.md` e `quack_tierlist.md` (template novo no `paths:` do segundo); conferir `CLAUDE.md` e `README.md`.

**Verificação** (cópia temporária, `docs/como_testar.md`, sem importar `main.py`; banco de 2027 criado só na cópia, com `salvar_voto` e `fechar_votacao`; bot falso com nome com HTML, nomes com acento e um votante ausente):
1. Empates com votos diferentes e com votos iguais em tiers vizinhos: frase nos dois times, com lado e motivo corretos; empate dentro do tier não gera frase.
2. Soma dos 5 tiers = votos do time = pessoas listadas; média calculada = exibida.
3. Time sem votos: 0 nos 5 tiers, "sem votos" e nenhuma seção de pessoas, sem erro. Tier com 0 votos não aparece na lista.
4. Pessoas: ordem alfabética, link certo, ausente como "Usuário desconhecido", nome com HTML como texto.
5. Situação: os três casos conferidos contra o verde de "Votos"; com 19 times jogados, o aviso.
6. 2026: modal com 1 voto por time, sem lista; resumo na página do time.
7. Navegador: abre com clique, toque e Enter; fecha dos três modos; devolve o foco; dois temas, 360 px e lista longa.
8. Ctrl+clique e JavaScript desligado levam à página do time; sem JavaScript, "Ver detalhes" não aparece.
9. Sem tierlist fechada: 200 nas duas páginas, sem resumo.
10. API: campos antigos mantidos, novos presentes, sem nome nem ID de votante.
11. Ordem e tiers iguais aos de antes, média e rodapé removidos, "Votos" igual e bancos do projeto com o mesmo hash.

**Riscos:** nomes mais visíveis (já públicos em "Votos"); tamanho da página cresce com os votantes; Voltar no celular pode sair da página; critério de `calcular_consenso` repetido no site; exemplo real de 2,40 não conferível nesta worktree.

## Impacto nos dados
Guardião (plano novo): **LIBERADO COM CONDIÇÕES**. Só leitura, sem schema, migração, backup nem autorização separada. Conferido em cópia: conexões `mode=ro`, votação aberta não vaza, `get_dados_votacao(2026, 1)` devolve `None`.
1. Contar com `consultas_projecao.get_db_connection(temporada)`, filtrando pelo `id` da votação exibida; nunca `tierlist_banco.get_db_connection`; nomes só por `get_dados_votacao`.
2. Times com 0 votos fora da busca de empate, dos dois lados.
3. "Mais votos no Tier X" só se for verdade para quem está à frente; senão, omitir a frase. "Ordem alfabética" só com os 5 totais iguais.
4. A média exibida é `tierlists.media`; soma e quantidade só detectam empate, sem arredondar.
5. Testes só na cópia (`bancos.RAIZ_PROJETO` conferido) e nenhum `.db` novo em `data/` do projeto.
6. Um só ID: as páginas chamam `dados_votos` com `dados["tierlist"]["votacao_id"]`, nunca com `get_votacoes_fechadas()[0]`.
7. Pessoas só como variável do template: nada em `resumo_tierlist`, no segundo item de `dados_projecao_clube` nem nos campos de `clubes` copiados para `tabela`.
8. Não alterar o cache de `dados_votos`: agrupar e ordenar em listas novas.
9. Tipos de ID: `montar_clube` devolve `id` como texto; `votos`, `tierlists` e `tiers_da_tabela` usam inteiro.
10. Falha ao ler as pessoas (`sqlite3.Error`) ou `dados_votos` igual a `None`: a página abre e o modal mostra um aviso no lugar da lista ("Não foi possível carregar quem votou."), sem omitir a seção em silêncio.
11. Testes extras: pessoas = total em cada time e tier; nenhum `user_id`, nome ou avatar em `/api/projecao`, `/api/projecao/{clube_id}` e `/api/2026/...`; `/2026/projecao` e página de time de 2026 sem nomes nem `teste`; votação nova aberta depois de uma fechada sem aparecer; segunda votação fechada com `SITE_CACHE_SECONDS` maior que 0.

## Design escolhido
`votos-time-modal-50.html` (base na opção B), em `C:\Users\bruno\AppData\Roaming\orca\chat-scratch\b747afaeaec05ce6dd776d3883d8fa6f\`. Aprovado com um ajuste: tier sem votos não aparece na lista de quem votou (o protótipo ainda mostra "Ninguém").
- Modal: escudo, nome, média e X no cabeçalho fixo; posição e votação; placar T1 a T5; empate em destaque; regra; pessoas por tier com avatar e link; "Ver página do time" só quando aberto pela tierlist. Cerca de 480px, com rolagem interna.
- Resumo "Tierlist do servidor", depois das métricas. Situação com texto, símbolo e cor: certo verde ✓, acima azul ↑, abaixo laranja ↓, aviso cinza com relógio.
- Notas do protótipo: centralização padrão do `<dialog>` com `max-height: calc(100dvh - 24px)`, sem copiar `encaixar` nem `encaixarNaParteVisivel`; `display: flex` só em `[open]`; avaliar travar a rolagem do fundo; clique fora só fecha se começou fora; devolver o foco com `preventScroll`; espaço não separável em "Tier N" e `nowrap` em "3-5-5-5-2"; `<template>` com `autoescape` no lugar do `innerHTML`.

## Qualidade (aplicadas / só listadas)
Aplicadas na volta 1 (nenhuma "só listar"):
- Q1: vagas por tier no modal vindas de `TAMANHOS_TIERS`, por um global do Jinja
- Q2: `link_time` passado pelo nome em `conteudo_time`
- Q3: tier na tabela buscado uma vez só em `_montar_times`
- Guardião: log quando `dados_votos` devolver `None`

## Arquivos alterados
- `src/site/consultas_projecao.py`: contagem por time e tier da votação exibida; `votacao_id`; por time, `tier`, `posicao`, `votos`, `total_votos`, `empate`, `tier_tabela` e `situacao`; funções `achar_empate`, `situacao_do_time` e `agrupar_pessoas`
- `src/site/rotas.py`: `contexto_modal_time` (pessoas só no template) e `resumo_tierlist`
- `src/site/templates/_votos_time.html` (novo): conteúdo do modal, `<dialog>`, resumo, estilo e script
- `src/site/templates/projecao.html`, `projecao_clube.html` e `_tierlist_estilo.html`

Diferenças do plano, decididas pelo dev-site: sem rodada gravada aparece "Votação · N votantes"; a API também traz `tier` e `tier_tabela`; `aria-haspopup` é posto pelo script; a rolagem do fundo é travada por CSS (`:has`).

## Testes
**1ª rodada: APROVADO.** Em cópia temporária, com banco de 2027 de exemplo (380 jogos, 32 votantes), Playwright e comparação com o `HEAD`. Passaram os 11 itens de "Verificação" e os extras do guardião: empates, contas, time sem votos, pessoas, situação (608 pares contra o verde de "Votos"), 2026, abrir e fechar por clique, toque e Enter, foco, Ctrl e botão do meio, sem JavaScript, sem tierlist, 42 endereços da API, cache e falha de leitura. Console sem erros e bancos do projeto com o mesmo hash.
- Defeito (baixa): a 360 px, nome longo quebra no meio da palavra no cabeçalho do modal. Enviado na volta 1.
- Não testado: aparelho de toque real, Safari, Firefox, leitor de tela, Cmd+clique, nomes e avatares reais do Discord e dados de produção (inclusive o exemplo de 2,40).

**2ª rodada (depois da volta 1): APROVADO, sem falhas.** Nomes inteiros nos 20 times de 2027 e nos 20 de 2026, a 320, 360, 390, 480 e 481 px; desktop igual ao da 1ª rodada; regressão completa, exceto o cache com tempo maior que zero (passou na 1ª). Capturas em `modal-desktop-50.png`, `modal-celular-50.png` e `resumo-time-50.png`, na pasta de visuais do chat do Orca.

**3ª rodada (com a #51 junto): APROVADO, sem falhas.** Marcas da #51 idênticas às da `develop`; modal e resumo iguais aos da 2ª rodada; `no_tier`, `situacao`, placa e verde de "Votos" coerentes; ordenação, links da tabela, estados sem dados, 2026 e 42 endereços da API. Não repetidos: falha simulada ao ler quem votou (o guardião repetiu), cache maior que zero no navegador e medida dos 20 nomes.

## Revisão
**APROVADO**, sem problemas: escopo, bugs, dados, privacidade, escape, regras do projeto, documentação e design conferidos por leitura do diff e das capturas.

**Merge com a `develop`: APROVADO.** Nada das duas tasks se perdeu; só dois acertos de texto, na pendência nova e neste registro.

## Fora do escopo

### A regra "time no lugar certo" é calculada duas vezes na projeção
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/site/consultas_projecao.py`, `situacao_do_time` (dentro de `_montar_times`) e `marcar_no_tier`

**O que acontece:** as duas comparam o tier do servidor com o tier da posição atual, cada uma com a sua chamada a `tiers_da_tabela`. Uma gera `situacao` e a outra, `no_tier`.
**Quando acontece:** em toda consulta da projeção com tierlist fechada, a partir de 2027. Hoje os resultados coincidem.
**Impacto:** quem mudar a regra em um lugar e esquecer o outro deixa a tabela e a página do time discordando.
**Sugestão:** calcular uma vez e derivar `no_tier` da situação "certo".
- Etapa: dev-site (merge com a #51)
- Destino: documentada em docs/pendencias/time-no-lugar-certo-calculado-duas-vezes.md

### O card da tierlist mostra "Votação da rodada None" quando a rodada não foi gravada
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/templates/projecao.html`, nota no topo do card "Tierlist do servidor"

**O que acontece:** o texto usa `T.rodada_referencia` sem verificar se há valor. A linha é anterior a esta task. O modal e o resumo novos já tratam o caso.
**Quando acontece:** se a última votação fechada tiver `rodada_referencia` nula. Não foi verificado se o fluxo atual do bot chega a gravar isso.
**Impacto:** só visual, com o card e o modal mostrando textos diferentes para a mesma votação.
**Sugestão:** usar no card a macro `linha_votacao`, de `_votos_time.html`, mantendo a data de fechamento.
- Etapa: revisor
- Destino: documentada em docs/pendencias/tierlist-card-rodada-none.md (como risco: o fluxo atual não grava rodada nula)

### O critério de desempate da tierlist está repetido no site
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/site/consultas_projecao.py`, `achar_empate`; `src/quack_tierlist/projecao.py`, `calcular_consenso`

**O que acontece:** o site refaz a comparação "votos nos tiers melhores, depois nome" para explicar o empate. O plano já cita isso como risco.
**Quando acontece:** ao mudar o critério em `calcular_consenso`.
**Impacto:** a frase do empate some quando o gravado não confirma o motivo, e a regra escrita no modal fica desatualizada.
**Sugestão:** se o critério mudar, extrair a chave de ordenação para uma função em `projecao.py` e usá-la nos dois lugares.
- Etapa: analista-qualidade
- Destino: documentada em docs/pendencias/desempate-da-tierlist-repetido-no-site.md

### "3-5-5-5-2" está fixo no passo a passo da pré-temporada
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/site/templates/projecao.html`, passo "Votar"

**O que acontece:** o texto repete os valores de `TAMANHOS_TIERS`, e a linha não foi alterada nesta execução.
**Quando acontece:** ao mudar os tamanhos dos tiers.
**Impacto:** a página informaria uma distribuição errada.
**Sugestão:** usar o mesmo global criado para o modal (Q1).
- Etapa: analista-qualidade
- Destino: documentada em docs/pendencias/vagas-dos-tiers-fixas-no-passo-a-passo.md

### O site não declara `color-scheme` no tema escuro
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/templates/base.html`, bloco `prefers-color-scheme: dark`

**O que acontece:** as cores mudam, mas as barras de rolagem continuam claras. No modal escuro aparece uma faixa branca ao lado da lista.
**Quando acontece:** tema escuro com barra de rolagem visível (computador).
**Impacto:** só visual.
**Sugestão:** declarar `color-scheme: light dark` no `:root`.
- Etapa: testador
- Destino: documentada em docs/pendencias/site-sem-color-scheme-no-tema-escuro.md

### O dev-site não consegue fazer o teste em cópia temporária que a tarefa pede
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `.claude/hooks/restringir_escrita.py`, limite do `dev-site`

**O que acontece:** o `Write` fora do projeto é bloqueado, mas a tarefa pede teste numa cópia temporária fora do projeto. Um `mkdir` pelo terminal não foi barrado.
**Quando acontece:** quando o `dev-site` precisa gravar um script de teste, como o de `docs/como_testar.md`.
**Impacto:** o agente entrega sem testar no navegador, e o limite vale de forma diferente entre `Write` e terminal.
**Sugestão:** liberar a pasta temporária para o `dev-site` ou deixar claro na esteira que o teste em cópia é só do testador. É mudança na esteira, feita fora dela.
- Etapa: dev-site
- Destino: documentada em docs/pendencias/dev-site-nao-grava-script-de-teste.md

### O designer-site não recebe as ferramentas de que depende para entregar
- Tipo: bug
- Gravidade: alta
- Onde: `.claude/agents/designer-site.md`, campo `tools`

**O que acontece:** o agente lista `mcp__claude-artifacts__*`, mas elas não chegam à sessão. Sem `Write`, ele não tem alternativa.
**Quando acontece:** nesta execução e na de 2026-12-27. Não se sabe por que o servidor não está disponível.
**Impacto:** a etapa de design para em toda task que muda a aparência do site.
**Sugestão:** corrigir a disponibilidade do servidor ou dar ao agente uma saída em HTML local, com escrita restrita a uma pasta fora do projeto. É mudança na esteira, feita fora dela e com plano aprovado.
- Etapa: designer-site
- Destino: task #54

### Cores e marca de tier estão duplicadas em dois templates
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/site/templates/projecao_clube.html` e `src/site/templates/_tierlist_estilo.html`, `--tier1` a `--tier5` e `.marca-tier`

**O que acontece:** os dois arquivos definem os mesmos valores.
**Quando acontece:** ao mudar uma cor de tier em só um deles.
**Impacto:** a tierlist e a página do time ficariam com cores diferentes.
**Sugestão:** mover as cores e `.marca-tier` para um arquivo comum aos dois templates.
- Etapa: designer-site
- Destino: documentada em docs/pendencias/cores-de-tier-duplicadas-no-site.md

### Time sem jogo cadastrado some da tierlist do site
- Tipo: risco
- Gravidade: baixa
- Onde: `src/site/consultas_projecao.py`, `get_projecao`, filtro `c["clube_id"] in escudos`

**O que acontece:** o card só mostra times que aparecem em `partidas`, embora a tierlist gravada tenha os 20.
**Quando acontece:** com votação fechada e calendário incompleto no banco. Na cópia, com um só jogo cadastrado, apareceram 2 dos 20 times.
**Impacto:** a tierlist aparece incompleta e sem aviso. É improvável em 2027, porque a ESPN publica a temporada inteira.
**Sugestão:** montar os times do card a partir da tierlist gravada, não dos jogos.
- Etapa: guardiao-dados
- Destino: documentada em docs/pendencias/time-sem-jogo-some-da-tierlist-do-site.md
