# Quack Bot — Documentação

Bot de Discord (discord.py) do servidor **Bobeira**. Esta pasta documenta cada componente do bot: comandos, regras de negócio, origem dos dados, tratamentos e pontos de atenção do código atual.

> A documentação descreve o comportamento **como está no código**. Comportamentos suspeitos ou inconsistentes aparecem na seção **"Pontos de atenção"** de cada arquivo — eles não foram corrigidos.

## Como esta pasta funciona

Os arquivos estão em `.claude/rules/`. Cada um tem um frontmatter `paths:` com o Cog e **todos** os arquivos de `src/` e `static/` que ele usa. O Claude Code carrega o doc automaticamente quando trabalha com algum desses arquivos. Este `README.md` não tem `paths`, então é carregado sempre.

**Regras de manutenção:**

- Ao mudar comportamento, comandos, schema ou regras de negócio de uma feature, atualize o doc dela no mesmo trabalho.
- Ao criar ou remover um arquivo usado por uma feature, ajuste o `paths:` do doc correspondente.
- Ao criar um Cog novo em `commands/`, crie `.claude/rules/<nome_do_arquivo>.md` com o frontmatter `paths:` (o Cog + os arquivos de `src/` e `static/` que ele usa) e adicione-o ao índice abaixo.
- Mantenha o mesmo formato dos outros docs: comandos com parâmetros e fluxo, origem dos dados, regras de negócio e "Pontos de atenção".

## Índice

| Arquivo | Componente | Comandos / gatilhos |
|---|---|---|
| [arquitetura.md](arquitetura.md) | Inicialização, scheduler, bancos, utilitários, variáveis de ambiente | — |
| [quack_bet.md](quack_bet.md) | Quack Bet (Brasileirão) — consulta | `/proximos_jogos`, `/ranking_quack_bet` |
| [quack_bet_aposta.md](quack_bet_aposta.md) | Quack Bet (Brasileirão) — operação e pontuação | `/catalogar_jogos`, `/registrar_resultado`, `/arquivar_jogo`, `/listar_jogos`, `/listar_usuarios`, `/listar_palpites` + tarefas automáticas (inclui o resultado pela ESPN) |
| [sincronizar_rodadas.md](sincronizar_rodadas.md) | **Temporário:** grava a rodada nos jogos já cadastrados (remover depois de usar) | `/sincronizar_rodadas` |
| [quack_bet_copa.md](quack_bet_copa.md) | Quack Bet da Copa do Mundo 2026 (encerrada, só consulta) | `/ranking_copa` |
| [guess.md](guess.md) | Jogo de adivinhar idol de K-pop | `/guess_idol`, `!guess`, `!gs` |
| [aniversario_bobo.md](aniversario_bobo.md) | Cadastro de aniversários dos membros | `/adicionar_aniversario`, `/remover_aniversario`, `/listar_aniversarios` |
| [aniversario_alerta.md](aniversario_alerta.md) | Aviso diário de aniversariantes | tarefa diária 10:00 |
| [music.md](music.md) | Calendário de lançamentos de K-pop (scraping) | `/calendario_kpop` |
| [images.md](images.md) | Montagem de imagem em templates de idols | `/idols` |
| [message.md](message.md) | Reações automáticas por palavra-chave | listener `on_message` |
| [social_links.md](social_links.md) | Correção de links de redes sociais | listener `on_message` + botões |
| [quack_tierlist.md](quack_tierlist.md) | Tierlist dos times e projeção de pontos do Brasileirão | `/tierlist_votar`, `/tierlist`, `/tierlist_abrir`, `/tierlist_fechar`, `/tierlist_sincronizar` + sincronização automática |
| [site.md](site.md) | Site de visualização do Quack Bet (Brasileirão 2027 e 2026, e Copa do Mundo) | servidor web `aiohttp` no processo do bot |

## Visão rápida

```
main.py ──► carrega todo commands/*.py como extensão (Cog)
        ──► sincroniza slash commands (bot.tree.sync)
        ──► inicia src/schedule.py (tarefas periódicas)

commands/  → Cogs: definem comandos e listeners (camada Discord)
src/       → lógica, acesso a banco (SQLite) e chamadas externas, por feature
src/data/  → JSONs estáticos (clubes, idols, templates, cores, links)
static/    → imagens, gifs, fontes, templates e o JSON de classificação da Copa (usado pelo site)
```

## Esteira de desenvolvimento (`/nova-feature`)

Recebe o número de uma issue ou um pedido em texto e termina num PR para a `develop`. É coordenada pela skill `.claude/skills/nova-feature/SKILL.md`: a conversa principal é o orquestrador e escolhe a rota pelas áreas que o `planejador` indica. Os agentes ficam em `.claude/agents/`.

```
só docs:        planejador → ⛔ entrevista → ⛔ plano → documentador → revisor → PR

bot e/ou site:  planejador → ⛔ entrevista → guardiao-dados (plano) → ⛔ plano e dados
                → designer-site → ⛔ design (só se a aparência do site mudar)
                → dev-bot → dev-site
                → [ guardiao-dados (diff) | analista-qualidade | testador ] em paralelo
                → correções numa lista única (no máximo 2 voltas)
                → documentador → revisor → PR
```

- **Entrevista:** o `planejador` investiga o código e devolve uma rodada de até 4 perguntas, com recomendação, e a lista do que assumiu. O orquestrador pergunta ao usuário e devolve as respostas ao mesmo `planejador`, até não haver decisão em aberto. Sem perguntas, o usuário confirma o que foi assumido. As respostas ficam no registro. As regras estão na skill `.claude/skills/grill-me/SKILL.md`, adaptada da Grill Me de Matt Pocock (MIT), que também funciona sozinha com `/grill-me`.
- **Aprovações:** plano, design e mudanças de dados. Merge e deploy são sempre do usuário.
- **Orca:** o `orca.yaml` roda `.claude/esteira/preparar_worktree.py` em cada worktree nova, espera ele terminar e inicia `/nova-feature <nº da issue>`. O script copia os bancos de `data/` (originais em somente leitura) e o `.claude/settings.local.json`. Ele não sobrescreve o que já existe e nunca copia o `.env`. Também não instala dependências, porque as worktrees usam o mesmo Python do projeto principal.
- **Mudanças na própria esteira** (agentes, hooks, skills, `orca.yaml`) são feitas fora dela, com plano aprovado.
- **Foco no pedido:** cada agente lista o que encontrar fora do escopo na seção "Fora do escopo", sem corrigir. O orquestrador mostra os títulos a cada etapa e guarda a descrição completa no registro, com o destino de cada um.
- **Pendências:** depois do PR, a esteira pergunta se o usuário quer conversar sobre os achados daquela execução. Cada um vira issue, é documentado pelo `documentador` em `docs/pendencias/` ou é descartado. A skill `/pendencias` (`.claude/skills/pendencias/SKILL.md`) lista as guardadas, investiga no código atual e cria a issue com o OK do usuário. Formato em [docs/pendencias/README.md](../../docs/pendencias/README.md). Os "Pontos de atenção" destes docs continuam descrevendo o comportamento atual; a pendência é o que se pretende mudar.
- **Registro:** cada execução fica em `.claude/esteira/execucoes/AAAA-MM-DD-<slug>.md`, com o estado de cada etapa. Rodar de novo para a mesma issue continua da primeira etapa não concluída.
- **Guardião de dados:** além do agente, o hook `.claude/hooks/guardiao_dados.py` (em `.claude/settings.json`) vale para qualquer sessão. Ele bloqueia escrita direta em `.db` e pede confirmação antes de mudar schema, nome de banco, a temporada ativa de um banco (`TEMPORADA_QUACK_BET`, `TEMPORADA_TIERLIST`, `TEMPORADA_COPA`) ou o padrão do nome (`COMPETICAO_*`, `SUFIXO_TIERLIST`, `PASTA_QUACK_BET`), `FAIXAS_POR_TEMPORADA` ou `DELETE`, e antes de comandos que apaguem, movam ou sobrescrevam bancos ou a pasta `data/`. Nos comandos, ele avalia o **alvo** (`.claude/hooks/alvos_comando.py`), não o texto todo: cópias e testes em pastas temporárias são livres. Se não consegue saber o alvo e o comando cita um banco, pergunta. Edições em `.md` são livres, e scripts temporários só perguntam se citarem um banco do projeto junto com escrita.
- **Liberação dos docs:** o Claude Code protege toda a pasta `.claude/` e pergunta a cada edição, mesmo com `Edit` e `Write` liberados. O hook `.claude/hooks/liberar_docs.py` (evento `PermissionRequest`) aprova sozinho `Edit` e `Write` nos `.md` de `.claude/rules/` e `.claude/esteira/execucoes/`. Agentes, hooks, skills, configurações e escritas pelo terminal em `.claude/` continuam perguntando.
- **Limites por agente:** `.claude/hooks/restringir_escrita.py`, no frontmatter de cada agente, define onde ele pode escrever (dev-bot: bot; dev-site: `src/site/`; documentador: `CLAUDE.md`, `README.md`, `.claude/rules/*.md`, `docs/*.md` e `.github/*.md`; testador: só fora do projeto).
- **Documentação:** `CLAUDE.md`, `README.md` (raiz), `.claude/rules/`, `docs/` e os `.md` de `.github/` são responsabilidade do `documentador`, que confere o `CLAUDE.md` e o `README.md` em toda execução.
- **Qualidade:** as regras de Clean Code e SOLID ficam na skill `.claude/skills/padrao-qualidade-quack/SKILL.md`. Sugestões que não mudam o comportamento são aplicadas sem perguntar; as outras vão listadas no PR.

### Situações sem fluxo próprio

- **PR recusado ou com correções pedidas:** peça a correção na mesma conversa, citando os comentários do PR. `/nova-feature <nº>` não serve: não retoma uma execução concluída nem lê os comentários do PR. Se a conversa foi encerrada:
  1. Na mesma worktree, rode `claude --resume` e escolha a conversa.
  2. Se não der, rode ali `/nova-feature <correção em texto, citando o PR e os comentários>`. É uma execução nova, na mesma branch, que atualiza o PR se ele ainda estiver aberto. **Este caminho ainda não foi testado.**
- **Worktree do Orca que abre sem iniciar a esteira:** aconteceu na #30, sem causa conhecida. Envie `/nova-feature <nº>` à mão na conversa da worktree.

### Plugins do Claude Code

A **lista oficial** fica em `.claude/settings.json`: `enabledPlugins` diz quais plugins o projeto usa e `extraKnownMarketplaces` diz de onde baixar os que não vêm do diretório da Anthropic. Ao abrir o projeto, o Claude Code oferece a instalação. Esta tabela explica o uso e **deve listar exatamente os mesmos plugins** que o `enabledPlugins`. Plugins pessoais vão em `.claude/settings.local.json` e não entram aqui.

| Plugin | Origem | Usado por | Para quê | Se faltar |
|---|---|---|---|---|
| `frontend-design` | Anthropic | designer-site, dev-site | Direção visual e qualidade das telas | Seguem o visual de `base.html` e as regras do agente |
| `playwright` | Anthropic (MCP da Microsoft) | testador | Abrir as telas do site e tirar capturas em desktop e celular | Testa o site só por requisição HTTP |
| `pyright-lsp` | Anthropic | analista-qualidade, dev-bot, dev-site | Checagem de tipos e nomes. Exige o `pyright` instalado (`npm install -g pyright`) | Análise só por leitura do código |
| `pr-review-toolkit` | Anthropic | analista-qualidade (`code-simplifier`), revisor (`code-reviewer`, `silent-failure-hunter`) | Segunda opinião em qualidade e bugs | Seguem os próprios checklists |
| `superpowers` | obra/superpowers, pelo diretório da Anthropic | planejador (`writing-plans`), dev-bot (`systematic-debugging`), testador (`verification-before-completion`) | Método de planejamento, depuração e verificação | Seguem os próprios roteiros |
| `context7` | Upstash (`context7-marketplace`) | planejador, dev-bot, dev-site | Documentação atual de discord.py, aiohttp e Jinja2 | Usam o código existente como referência |
| `hookify` | Anthropic | nenhum agente (uso manual) | Criar regras de hook a partir de conversas, complementando o guardião de dados | — |

Não são plugins: `simplify` e `code-review` vêm com o Claude Code, e `graphify` é uma skill do usuário (`~/.claude/skills/`) com CLI Python, instalada por cada pessoa.

**Manutenção:** ao adicionar ou remover um plugin do `enabledPlugins`, o `documentador` atualiza esta tabela. A preparação do `/nova-feature` compara a tabela com o `settings.json` e avisa se estiverem diferentes.

## Rodando

```
pip install -r requirements.txt
python main.py
```

Planejamento da próxima temporada: [docs/planejamento_brasileirao_2027.md](../../docs/planejamento_brasileirao_2027.md).

Configuração em `.env` (ver [arquitetura.md](arquitetura.md#variáveis-de-ambiente)). Deploy na Square Cloud (`squarecloud.config`, `MAIN=main.py`, 1792 MB, `SUBDOMAIN` do site). Não há testes automatizados: para testar sem tocar no Discord nem nos bancos, siga [docs/como_testar.md](../../docs/como_testar.md).
