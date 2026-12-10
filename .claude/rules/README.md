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
| [quack_bet_aposta.md](quack_bet_aposta.md) | Quack Bet (Brasileirão) — operação e pontuação | `/catalogar_jogos`, `/registrar_resultado`, `/listar_jogos`, `/listar_usuarios`, `/listar_palpites`, `/recalcular_pontos` + tarefas automáticas |
| [quack_bet_copa.md](quack_bet_copa.md) | Quack Bet da Copa do Mundo 2026 | `/postar_rodada_copa`, `/registrar_resultado_copa`, `/adicionar_pontos_faltantes_copa`, `/jogos_sem_resultado_copa`, `/palpite_copa`, `/meus_palpites`, `/jogos_copa`, `/copa_meus_palpites`, `/ranking_copa`, `/ranking_acertos_apostas_copa` |
| [cartola.md](cartola.md) | Mercado do Cartola FC | `/cartola` + alerta automático |
| [guess.md](guess.md) | Jogo de adivinhar idol de K-pop | `/guess_idol`, `!guess`, `!gs` |
| [aniversario_bobo.md](aniversario_bobo.md) | Cadastro de aniversários dos membros | `/adicionar_aniversario`, `/remover_aniversario`, `/listar_aniversarios` |
| [aniversario_alerta.md](aniversario_alerta.md) | Aviso diário de aniversariantes | tarefa diária 10:00 |
| [aniversario_idol.md](aniversario_idol.md) | Aniversários de idols (scraping) | `/aniversario_idol` |
| [music.md](music.md) | Calendário de lançamentos de K-pop (scraping) | `/calendario_kpop` |
| [images.md](images.md) | Montagem de imagem em templates de idols | `/idols` |
| [message.md](message.md) | Reações automáticas por palavra-chave | listener `on_message` |
| [social_links.md](social_links.md) | Correção de links de redes sociais | listener `on_message` + botões |
| [quack_tierlist.md](quack_tierlist.md) | Tierlist dos times e projeção de pontos do Brasileirão | `/tierlist_votar`, `/tierlist`, `/tierlist_abrir`, `/tierlist_fechar`, `/tierlist_sincronizar` + sincronização automática |
| [site.md](site.md) | Site de visualização do Quack Bet (Brasileirão e Copa do Mundo) | servidor web `aiohttp` no processo do bot |

## Visão rápida

```
main.py ──► carrega todo commands/*.py como extensão (Cog)
        ──► sincroniza slash commands (bot.tree.sync)
        ──► inicia src/schedule.py (tarefas periódicas)

commands/  → Cogs: definem comandos e listeners (camada Discord)
src/       → lógica, acesso a banco (SQLite) e chamadas externas, por feature
src/data/  → JSONs estáticos (clubes, idols, templates, cores, links)
static/    → imagens, gifs, templates e JSONs da Copa
```

## Rodando

```
pip install -r requirements.txt
python main.py
```

Planejamento da próxima temporada: [docs/planejamento_brasileirao_2027.md](../../docs/planejamento_brasileirao_2027.md).

Configuração em `.env` (ver [arquitetura.md](arquitetura.md#variáveis-de-ambiente)). Deploy na Square Cloud (`squarecloud.config`, `MAIN=main.py`, 1792 MB, `SUBDOMAIN` do site). Não há testes automatizados.
