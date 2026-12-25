---
name: pendencias
description: Conversa sobre as pendências do Quack Bot (bugs, riscos e melhorias guardados em docs/pendencias/) para entender cada uma e transformá-la em task. Use quando o usuário quiser ver, discutir, priorizar ou resolver pendências.
argument-hint: [assunto, arquivo ou gravidade]
---

# /pendencias — da pendência à task

Filtro pedido: **$ARGUMENTS**

O objetivo é o usuário **entender** o problema e sair com uma task robusta. Esta skill não corrige código: a correção é feita depois, com `/nova-feature <nº>`.

## 1. Mostrar a lista

1. Leia os arquivos de `docs/pendencias/` (menos o `README.md`, que define o formato).
2. Procure em `.claude/esteira/execucoes/` por `Destino: a tratar`: são achados de execuções em que o usuário não respondeu. Inclua-os, marcados como "ainda não documentada".
3. Aplique o filtro, se houver. Se ele apontar para uma única pendência, vá direto para a conversa.
4. Mostre a lista agrupada por gravidade, com número, título e uma linha de impacto. Sem filtro e com mais de 10, detalhe as altas e médias e só conte as baixas.
5. Recomende por qual começar, com o motivo, e pergunte qual o usuário quer discutir.

## 2. Conversa sobre uma pendência

Uma de cada vez. A `/nova-feature` também usa este roteiro.

1. **Investigue antes de falar.** Leia o código atual citado em "Onde" e o doc da feature em `.claude/rules/`. Confirme se o problema ainda existe, o que o causa e o que mais depende daquele trecho. Só leitura: não rode o bot nem escreva em banco.
2. **Explique em linguagem simples**, como mensagem na conversa: onde está (arquivo e função), o que acontece passo a passo, um exemplo concreto, quem é afetado e o que ocorre se nada for feito. Diga o que confirmou e o que é suposição.
3. **Proponha a solução.** Se houver mais de um caminho, mostre até 3, com o que cada um custa, e recomende um.
4. **Tire as dúvidas** até o usuário decidir. Pergunte só o que muda a task.
5. **Decisão:**
   - **Virar task:** siga a seção 3.
   - **Deixar documentada:** crie ou atualize o arquivo com o que a conversa esclareceu.
   - **Descartar:** confirme o motivo e remova o arquivo.

Se a pendência já estiver resolvida no código, mostre a evidência e proponha removê-la.

## 3. Criar a task

1. Procure duplicata com `gh issue list --state open --search "<termos>"`. Se houver, proponha complementar a existente.
2. Escreva a issue com as seções de `.github/ISSUE_TEMPLATE/task.md`:
   - **Descrição:** o problema, onde está, quando acontece, o impacto, a solução escolhida e o que fica de fora.
   - **Tarefas:** passos concretos, com os arquivos envolvidos.
   - **Critérios de Aceitação:** resultados que dá para conferir, incluindo o caso que hoje falha.
3. Se envolver banco, schema ou pontuação, diga isso na Descrição. A issue não autoriza a mudança: a esteira pergunta de novo.
4. Mostre o texto completo na conversa e **espere o OK**. Nenhuma issue é criada sem ele.
5. Crie com `gh issue create --title "<título>" --label "<label>" --body-file <arquivo temporário fora do projeto>`. Label: `bug`, `enhancement` ou `documentation`. O repositório pode ser público: não inclua token, dados pessoais nem IDs de usuários.
6. Remova o arquivo da pendência: a issue passa a ser a fonte.

## 4. Encerrar

- Para um achado que veio de um registro, troque `Destino: a tratar` pelo destino: `task #<nº>`, `documentada em docs/pendencias/<arquivo>` ou `descartada: <motivo>`.
- Resuma: tasks criadas (com links), documentadas, descartadas e quantas restam.
- Se houver arquivos alterados, ofereça o commit. Se ele só mexer em `docs/pendencias/`, vai **direto na `develop`** (commit e push), sem task, branch nem PR. Qualquer outro arquivo segue o fluxo normal. Quando a conversa vier da `/nova-feature`, quem faz o commit é ela.
