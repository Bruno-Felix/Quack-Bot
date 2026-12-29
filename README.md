# Quack Bot

### Funcionalidades

- **Quack Bet (Brasileirão):** palpites de vitória, empate ou derrota, feitos por reação na mensagem de cada jogo. Quem acerta ganha mais pontos quanto menos gente acertou. Se um jogo com palpites for adiado em mais de 5 dias, ou ficar sem data, os palpites são apagados e o jogo é postado de novo quando tiver nova data. O bot registra o placar sozinho a partir da ESPN, pontua e publica no canal; se não conseguir, avisa, e um `quack mod` registra na mão com `/registrar_resultado`. O primeiro resultado registrado é definitivo. O bot e o site mostram a rodada de cada jogo (tabela da CBF, a partir de 2027).
  - `/proximos_jogos`: próximos jogos cadastrados.
  - `/ranking_quack_bet`: ranking por pontos, por acertos ou da Tierlist.
- **Quack Bet da Copa 2026:** encerrado, só para consulta.
  - `/ranking_copa`: ranking final.
- **Tierlist do Brasileirão:** os membros distribuem os 20 times em tiers, e a média dos votos gera uma projeção de pontos.
  - `/tierlist_votar`: vota ou muda o voto, com a votação aberta.
  - `/tierlist`: mostra a tierlist do servidor. Com a opção `pessoa`, mostra o voto dela na última votação fechada, com os times certos marcados (a partir de 2027).
  - Ranking da Tierlist (a partir de 2027): soma os times que cada pessoa colocou no tier certo em cada ciclo de votação. No fim da temporada, soma também a primeira votação contra a tabela final. Aparece no `/ranking_quack_bet` e no site.
- **Site:** ranking, jogos, palpites por jogador e projeção do Brasileirão 2027 e 2026, além da Copa. Em Projeção, a página "Votos" (só 2027) mostra a tierlist de cada pessoa e o ranking de acertos, clicar num time da tierlist do servidor mostra os votos dele por tier (em 2027, também quem votou em cada um) e a tabela marca os times cuja posição atual está na faixa do tier dado pelo servidor (a partir de 2027). Roda junto com o bot. Para o `/tierlist` e o ranking da Tierlist trazerem o link da página, preencha `SITE_URL` no `.env` com o endereço do site. Detalhes em [`site.md`](.claude/rules/site.md).
- **Aniversários:** o bot avisa os aniversariantes do dia às 10:00.
  - `/adicionar_aniversario`, `/remover_aniversario` e `/listar_aniversarios`.
- **Guess de idols de K-pop:**
  - `/guess_idol` ou `!guess`: adivinhe o idol sorteado, com dicas a cada erro.
  - `!gs`: rodadas de 60 segundos no chat.
- **Calendário de K-pop:**
  - `/calendario_kpop`: lançamentos do mês.
- **Montagem de imagens:**
  - `/idols`: coloca um avatar ou uma imagem no template de um idol.
- **Links sociais:** links crus de X/Twitter, Instagram, TikTok e Reddit são sanitizados e
  reenviados com embeds aprimorados, alternância de domínio e controles privados.
  Os domínios e alternativas podem ser editados em
  [`src/data/social_links.json`](src/data/social_links.json). Cada entrada aceita
  `source_domains`, `standard`, `alternatives` e `raw_alternatives`, permitindo
  adicionar novos serviços sem alterar o código. Os links corrigidos são enviados
  no formato `[quack!](link_do_video)` e têm os parâmetros de rastreamento
  removidos. Mensagens contendo vários links são processadas integralmente, com
  uma correção independente para cada link.
- **Reações automáticas:** o bot reage a mensagens com `kaede`, `medica`, `cafe`, `chuu` ou `endrick`, e `/malu`, enviado como mensagem, responde com um GIF.

Os comandos de operação (catalogar jogos, registrar resultados, abrir a votação da tierlist) estão no [índice da documentação](.claude/rules/README.md#índice).

### Esteira de desenvolvimento com IA

O desenvolvimento usa uma esteira de subagentes do [Claude Code](https://code.claude.com/docs/en/sub-agents). Com o Claude Code aberto no projeto, rode:

```
/nova-feature <número da issue ou o que você quer fazer>
```

O orquestrador escolhe os agentes de que a task precisa e para nas aprovações (⛔) até você responder:

| Etapa | Agente | Quando entra | O que faz |
|---|---|---|---|
| Planejamento | `planejador` | Sempre | Levanta as perguntas da entrevista, monta o plano e indica as áreas afetadas (bot, site, docs). |
| ⛔ Entrevista | | Sempre | Você responde às perguntas do `planejador`, em rodadas, antes de o plano ser escrito. |
| Dados | `guardiao-dados` | Bot ou site | Avalia o impacto do plano nos bancos SQLite. |
| ⛔ Plano | | Sempre | Você aprova o plano e, à parte, qualquer mudança de dados. |
| Design | `designer-site` | A aparência do site muda | Publica 3 opções de design como artefatos do Claude. |
| ⛔ Design | | A aparência do site muda | Você escolhe uma opção ou pede alterações. |
| Bot | `dev-bot` | Bot | Implementa a parte do bot (`commands/`, `src/`). |
| Site | `dev-site` | Site | Implementa a parte do site (`src/site/`). |
| Conferências, em paralelo | `guardiao-dados`, `analista-qualidade`, `testador` | Bot ou site | Procuram alteração de dados não autorizada, sugerem melhorias e testam em cópias dos bancos. |
| Documentação | `documentador` | Sempre | Atualiza `CLAUDE.md`, `README.md`, `.claude/rules/`, `docs/` e os `.md` de `.github/`. |
| Revisão | `revisor` | Sempre | Confere escopo, bugs, regras do projeto e documentação. |
| PR | | Sempre | Commit, push e PR para a `develop`. O merge e o deploy são seus. |

- **Pelo Orca:** ao criar uma worktree a partir de uma issue, o `orca.yaml` copia os bancos de `data/` e inicia a esteira com o número da issue. O `.env` não é copiado, então o bot não roda na worktree.
- **Qualidade:** melhorias que não mudam o comportamento são aplicadas direto; as outras são listadas no PR.
- **Foco no pedido:** problemas encontrados fora do que foi pedido não são corrigidos. Depois do PR, a esteira pergunta se você quer conversar sobre eles; cada um vira task, fica guardado em [`docs/pendencias/`](docs/pendencias/README.md) ou é descartado.
- **Pendências guardadas:** rode `/pendencias` (ou `/pendencias tierlist`, por exemplo) para entender uma pendência em detalhe e criar a task.
- **Proteção dos dados:** um hook (`.claude/hooks/guardiao_dados.py`) bloqueia escrita direta nos `.db` e pede confirmação antes de qualquer mudança de schema, de nome ou temporada ativa de banco, de regra de pontuação ou de remoção de dados.
- **Registro:** cada execução fica em `.claude/esteira/execucoes/`. Se ela for interrompida, rode o mesmo comando para continuar de onde parou.
- **Plugins:** a lista de plugins do Claude Code fica em `.claude/settings.json`, e o Claude Code oferece a instalação ao abrir o projeto. O `pyright-lsp` precisa também de `npm install -g pyright`. Para que serve cada plugin e qual agente usa: [tabela de plugins](.claude/rules/README.md#plugins-do-claude-code).

Detalhes técnicos em [`.claude/rules/README.md`](.claude/rules/README.md).

### Como rodar

#### Instalar dependencias
```
pip install -r requirements.txt
```

#### Rodar o Bot
Para isso é necessário criar um App para teste:
[criar_e_rodar_bot_discord.pdf](https://github.com/user-attachments/files/17167829/criar_e_rodar_bot_discord.pdf)

```
python main.py
```

Os bancos SQLite ficam em `data/` (as pastas são criadas na inicialização; caminhos em `src/utils/bancos.py`). Os do Quack Bet ficam em `data/quack_bet/` com o nome `quack_bet_{ano}_{competicao}[_{sufixo}].db` (ex.: `quack_bet_2026_br.db`, `quack_bet_2026_copa.db`, `quack_bet_2027_br_tierlist.db`); aniversários em `data/aniversario/` e guess em `data/guess/`. Se o log mostrar `[bancos] AVISO`, há um banco `.db` com nome ou local antigo que o bot não está usando: renomeie/mova-o para o caminho novo indicado na mensagem.
![image](https://github.com/user-attachments/assets/fbcfd87c-039b-4a59-ac6b-ad354fcaf987)
