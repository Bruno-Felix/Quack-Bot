# Quack Bot

### Funcionalidades
- **/hoje**: Comando de listagem das lançamentos de kpop do dia;
- **/semana**: Comando de listagem das lançamentos de kpop da semana;
- **!fifa**: Comando para chamada do pessoal para jogar FIFA;
- **Links sociais**: links crus de X/Twitter, Instagram e TikTok são sanitizados e
  reenviados com embeds aprimorados, alternância de domínio e controles privados.
  Os domínios e alternativas podem ser editados em
  [`src/data/social_links.json`](src/data/social_links.json). Cada entrada aceita
  `source_domains`, `standard`, `alternatives` e `raw_alternatives`, permitindo
  adicionar novos serviços sem alterar o código. Os links corrigidos são enviados
  no formato `[quack!](link_do_video)` e têm os parâmetros de rastreamento
  removidos. Mensagens contendo vários links são processadas integralmente, com
  uma correção independente para cada link;
- **Mencionada**:
   - Medica;
   - Maluca;
   - Quack. 

### Esteira de desenvolvimento com IA

O desenvolvimento usa uma esteira de subagentes do [Claude Code](https://code.claude.com/docs/en/sub-agents). Com o Claude Code aberto no projeto, rode:

```
/nova-feature <o que você quer fazer>
```

A esteira passa pelas etapas abaixo, nesta ordem, e para nas aprovações (⛔) até você responder:

| # | Etapa | Agente | O que faz |
|---|---|---|---|
| 1 | Planejamento | `planejador` | Monta o plano: arquivos, mudanças, impacto em banco e comandos. Decide se o site muda. |
| 2 | Dados | `guardiao-dados` | Avalia o impacto do plano nos bancos SQLite. |
| ⛔ | | | Você aprova o plano. |
| 3 | Design | `designer-site` | Só se o site mudar: publica 3 opções de design como artefatos do Claude. |
| ⛔ | | | Você escolhe uma opção ou pede alterações. |
| 4 | Bot | `dev-bot` | Implementa a parte do bot (`commands/`, `src/`). |
| 5 | Site | `dev-site` | Implementa a parte do site (`src/site/`) seguindo o design escolhido. |
| 6 | Dados | `guardiao-dados` | Revisa o diff procurando alteração de dados não autorizada. |
| 7 | Qualidade | `analista-qualidade` | Sugere até 7 melhorias (Clean Code e SOLID). |
| ⛔ | | | Você escolhe quais sugestões aplicar. |
| 8 | Testes | `testador` | Testa em cópias dos bancos, sem conectar ao Discord. |
| 9 | Documentação | `documentador` | Atualiza `CLAUDE.md`, `README.md`, `.claude/rules/` e `docs/`. |
| 10 | Revisão | `revisor` | Confere escopo, bugs, regras do projeto e documentação. |

- **Foco no pedido:** problemas encontrados fora do que foi pedido não são corrigidos. Eles aparecem numa lista "Fora do escopo" a cada etapa e no relatório final.
- **Proteção dos dados:** um hook (`.claude/hooks/guardiao_dados.py`) bloqueia escrita direta nos `.db` e pede confirmação antes de qualquer mudança de schema, de nome ou temporada ativa de banco, de regra de pontuação ou de remoção de dados.
- **Registro:** cada execução fica em `.claude/esteira/execucoes/`.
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
