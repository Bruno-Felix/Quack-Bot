---
name: nova-feature
description: Esteira de desenvolvimento do Quack Bot. Leva um pedido do planejamento à revisão, passando por subagentes especializados em sequência, com aprovações do usuário no plano, no design do site, nos dados e nas sugestões de qualidade.
argument-hint: <descrição do que deve ser feito>
disable-model-invocation: true
---

# /nova-feature — esteira de desenvolvimento

Pedido do usuário: **$ARGUMENTS**

Você (a conversa principal) é o **orquestrador**. Você não escreve código de produção nem documentação: chama os subagentes abaixo, **um de cada vez e em ordem**, passa o contexto entre eles, conduz as aprovações e consolida os achados.

## Regras da esteira

1. **Foco total no pedido.** Nenhuma etapa corrige, refatora ou "aproveita para melhorar" algo fora do que foi aprovado no plano.
2. **Fora do escopo.** Todo agente termina o relatório com a seção `## Fora do escopo`. Logo depois de cada etapa, mostre ao usuário os itens novos dessa etapa (uma linha cada) e acrescente-os ao registro da execução. Não os corrija.
3. **Subagentes não têm o histórico da conversa.** Cada chamada precisa levar tudo de que o agente precisa: o pedido, o plano aprovado (texto completo), o design escolhido, a lista de arquivos alterados e o caminho do registro da execução.
4. **Aprovações (⛔)** são feitas com `AskUserQuestion` e esperam a resposta. Sem resposta, nada avança.
5. **Dados.** Qualquer alteração de banco, schema, nome de banco ou regra de pontuação só acontece com autorização explícita do usuário (o hook `guardiao_dados.py` pede confirmação também).
6. **Nada de commit, push ou deploy.** No fim, ofereça o commit; só faça se o usuário pedir (sem assinatura do Claude, conforme o CLAUDE.md).
7. **Retrabalho limitado.** Se testes ou revisão reprovarem, devolva ao dev responsável com os problemas listados. Depois de 2 voltas sem resolver, pare e pergunte ao usuário.

## Etapa 0 — Preparação

1. `git status` e `git branch --show-current`. Se houver alterações não commitadas, avise e pergunte se continua.
2. **Plugins:** leia o `enabledPlugins` de `.claude/settings.json` e a tabela "Plugins do Claude Code" de `.claude/rules/README.md`.
   - Se as duas listas forem diferentes, avise o usuário e registre em "Fora do escopo" (etapa 0).
   - Se algum plugin da lista não estiver disponível na sessão, avise uma vez qual é, o comando `/plugin install <plugin>@<marketplace>` e o efeito descrito na coluna "Se faltar". Depois siga sem ele.
3. Crie o registro da execução em `.claude/esteira/execucoes/AAAA-MM-DD-<slug>.md` (data de hoje, slug curto do pedido) com:

```markdown
# <título do pedido>
- Data: AAAA-MM-DD · Branch: <branch>
- Pedido: <texto>

## Plano aprovado
## Impacto nos dados
## Design escolhido
## Sugestões de qualidade (aceitas / recusadas)
## Arquivos alterados
## Testes
## Revisão
## Fora do escopo
| Etapa | Arquivo | Problema | Gravidade |
|---|---|---|---|
```

## Etapa 1 — `planejador`

Passe: o pedido e o caminho do registro. Ele devolve: plano, a decisão **Precisa de site: sim/não** e os itens fora do escopo.

## Etapa 2 — `guardiao-dados` (análise do plano)

Passe: o pedido e o plano. Ele devolve: veredito (`LIBERADO`, `LIBERADO COM CONDIÇÕES` ou `BLOQUEADO`), o impacto em cada banco e as condições (por exemplo, backup antes do deploy).

**⛔ Aprovação 1 — plano e dados.** Mostre ao usuário o plano resumido, o veredito do guardião e as condições. Opções: aprovar, pedir ajustes (volte à etapa 1 com o pedido de ajuste) ou cancelar. Se o guardião bloquear, o plano só segue com a autorização explícita do usuário para a mudança de dados, registrada no arquivo da execução.

## Etapa 3 — `designer-site` (só se "Precisa de site: sim")

Passe: o pedido, o plano aprovado e as telas afetadas. Ele publica **3 opções** como artefatos do Claude e devolve os links e um resumo de cada opção.

**⛔ Aprovação 2 — design.** Mostre os 3 links e pergunte: opção A, B ou C, ou alterações. Em caso de alterações, continue o **mesmo** agente via `SendMessage` (ele mantém o contexto) com o pedido do usuário e repita a aprovação. Registre o link e a descrição da opção escolhida.

## Etapa 4 — `dev-bot` (se o plano tiver mudanças fora de `src/site/`)

Passe: o pedido e o plano aprovado. Ele devolve: arquivos alterados, o que mudou e como verificar.

## Etapa 5 — `dev-site` (se "Precisa de site: sim")

Passe: o pedido, o plano aprovado, o design escolhido (link e descrição) e o que o dev-bot alterou, já que o site lê esses dados.

## Etapa 6 — `guardiao-dados` (revisão do diff)

Passe: o plano aprovado, o veredito da etapa 2 e a lista de arquivos alterados. Ele revisa o `git diff` procurando alteração de dados não autorizada. Se reprovar, volte ao dev responsável.

## Etapa 7 — `analista-qualidade`

Passe: o plano e a lista de arquivos alterados. Ele devolve até 7 sugestões no formato `[Q<n>]`.

**⛔ Aprovação 3 — qualidade.** Pergunte quais sugestões aplicar (múltipla escolha). Envie as aceitas ao dev responsável (`dev-bot` ou `dev-site`, conforme o arquivo). Registre as aceitas e as recusadas.

## Etapa 8 — `testador`

Passe: o plano, os arquivos alterados e o "como verificar" dos devs. Ele devolve: o que testou, o resultado (passou/falhou com evidência) e o que não conseguiu testar. Se falhar, volte ao dev responsável e depois repita esta etapa.

## Etapa 9 — `documentador`

Passe: o plano, os arquivos alterados e o resumo das mudanças. Ele confere sempre o `CLAUDE.md` e o `README.md` e atualiza esses arquivos, `.claude/rules/` e `docs/` **somente no que a mudança afeta**. Nenhum outro agente edita documentação.

## Etapa 10 — `revisor`

Passe: o pedido, o plano aprovado, o design escolhido e a lista de arquivos. Ele confere o escopo, os bugs, as regras do CLAUDE.md e se a documentação corresponde ao diff. Se reprovar, volte à etapa responsável.

## Relatório final

Atualize o registro da execução e mostre ao usuário:

1. **O que foi feito**: arquivos alterados e o resumo por arquivo.
2. **Aprovações**: plano, design, dados e qualidade, com o que foi decidido.
3. **Testes**: o que passou e o que não foi testado.
4. **Fora do escopo**: a tabela completa e consolidada, sem repetições, ordenada por gravidade.
5. **Próximos passos**: deploy, condições do guardião (como backup) e a oferta de commit.
