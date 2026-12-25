# Cadastrar os emojis dos 4 times promovidos à Série A 2027
- Data: 2026-12-25 · Issue: #30 · Branch: Bruno-Felix/cadastrar-os-emojis-dos-4-times-promovidos-a-ser
- Pedido: preencher o `emoji` de Fortaleza, Juventude, Novorizontino e Vila Nova em `src/data/times_br_2027.json` e atualizar a documentação que diz que eles estão sem emoji. IDs informados pelo usuário (URLs dos ícones):
  - `<:time_fortaleza:1576407990188380301>`
  - `<:time_juventude:1576407872990879794>`
  - `<:time_novorizontino:1576407824576151684>`
  - `<:time_vilanova:1576407936257757275>`
- Rota: bot (`planejador` → `guardiao-dados` → plano → `dev-bot` → conferências → `documentador` → `revisor`)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, branch da worktree, plugins iguais à tabela; os 4 IDs respondem 200 no CDN do Discord |
| planejador | concluída | Só o JSON e 3 trechos de docs; site só para verificar |
| guardiao-dados (plano) | concluída | LIBERADO, sem condições |
| ⛔ Plano | concluída | Aprovado pelo usuário |
| dev-bot | concluída | 4 linhas do JSON preenchidas |
| guardiao-dados (diff) | concluída | LIBERADO, nenhum dado alterado |
| analista-qualidade | concluída | 0 sugestões |
| testador | concluída | PASSOU |
| documentador | concluída | 3 trechos em `.claude/rules/` |
| revisor | concluída | APROVADO |
| PR | concluída | https://github.com/Bruno-Felix/Quack-Bot/pull/31 |
| Pendências | concluída | 2 tasks criadas, 1 documentada |

## Plano aprovado
- `src/data/times_br_2027.json`, linhas 18 a 21: preencher só o campo `emoji` com os 4 valores do pedido.
- `.claude/rules/quack_tierlist.md`: linha 80 (os 20 clubes de 2027 têm emoji; escudo tracejado só como o caso de clube sem emoji) e linha 152 (remover "Os promovidos de 2027 estão sem emoji", manter a parte do clube fora do JSON).
- `.claude/rules/site.md`, linha 41: remover "(promovidos de 2027)", manter a regra do escudo vazado.
- Sem mudança em código, `src/site/`, banco, comandos ou tarefas.
- Verificação: formato e unicidade dos 20 emojis; diff de 4 linhas; `TierSelect`, `embed_voto` e `embed_tierlist` em 2027; `/projecao` e as páginas dos 4 clubes com banco temporário; `/2026/projecao` igual.
- Riscos: o bot precisa ter acesso aos emojis (conferir `/tierlist_votar` após o deploy); só vale após reiniciar; os 4 mudam de posição nas listas ordenadas por texto.

## Impacto nos dados
Nenhum. O emoji não é gravado nem usado como chave em nenhum banco. Testes devem apontar `bancos.PASTA_QUACK_BET` para fora do projeto.

## Design escolhido
Não se aplica.

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão.

## Arquivos alterados
- `src/data/times_br_2027.json`
- `.claude/rules/quack_tierlist.md`
- `.claude/rules/site.md`

## Testes
PASSOU (13 verificações, com banco temporário fora do projeto):
- JSON com 20 clubes, 20 emojis no formato certo e 20 IDs distintos; só 4 linhas mudaram e `times_br.json` está intacto.
- Menus do `/tierlist_votar`, embed do voto, fechamento e `/tierlist` mostram os 4 ícones (interaction falsa) e respeitam os limites do Discord.
- `/projecao` e as páginas dos 4 clubes sem `escudo-vazio` nem imagem quebrada, em 1280px e 390px.
- Páginas e API de 2026 idênticas byte a byte.

Não testado: acesso do bot aos 4 emojis no Discord real (conferir com `/tierlist_votar` após o deploy) e dados reais de 2027.

## Revisão
APROVADO, sem problemas. Conferir o acesso do bot aos emojis após o deploy.

## Fora do escopo
### A tabela de emojis fixos não cita o uso na tierlist
- Tipo: documentação
- Gravidade: baixa
- Onde: `.claude/rules/arquitetura.md`, linha do emoji `<:brasileirao:...>` na tabela de IDs fixos

**O que acontece:** A tabela lista só `quack_bet.py` e `quack_bet_aposta.py`, mas `commands/quack_tierlist.py` também usa o emoji, na constante `EMOJI_BRASILEIRAO`.
**Quando acontece:** Ao consultar a tabela para trocar esse emoji.
**Impacto:** Quem trocar o emoji seguindo o doc pode esquecer os títulos da tierlist.
**Sugestão:** Acrescentar `quack_tierlist.py` à linha, junto da pendência já existente `docs/pendencias/documentacao-desatualizada.md`.
- Etapa: planejador
- Destino: documentada em docs/pendencias/documentacao-desatualizada.md

### Clubes são ordenados pelo código do emoji, não pelo nome
- Tipo: melhoria
- Gravidade: baixa
- Onde: `commands/quack_tierlist.py`, `listar_clubes` e `embed_voto`

**O que acontece:** a ordenação usa `texto_clube`, que começa com `<:time_...>`. A ordem segue o nome interno do emoji.
**Quando acontece:** sempre que os clubes de um tier são listados na votação ou no voto público. Já ocorre hoje: o Atlético-MG (`time_cam`) aparece depois do Bragantino (`time_braga`).
**Impacto:** só visual, porque a lista pode parecer fora de ordem alfabética. Nenhum voto ou ponto é afetado.
**Sugestão:** ordenar pelo `nome` do clube nas duas funções.
- Etapa: guardiao-dados
- Destino: task #32

### O site não responde a `/favicon.ico`
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/rotas.py`, `criar_app`

**O que acontece:** o navegador pede `/favicon.ico` e recebe 404, o que gera um erro no console.
**Quando acontece:** observado no console do Playwright ao abrir o site local.
**Impacto:** só ruído no console; as páginas funcionam.
**Sugestão:** declarar um ícone em `base.html` ou criar a rota.
- Etapa: testador
- Destino: task #33
