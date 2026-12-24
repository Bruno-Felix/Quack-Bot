# Criar Template de Task
- Data: 2026-12-23 · Issue: #26 · Branch: Bruno-Felix/criar-template-de-task
- Pedido: criar um template de issue no GitHub (`.github/ISSUE_TEMPLATE/task.md`) com as seções Descrição, Tarefas e Critérios de Aceitação, documentar o padrão no `CLAUDE.md` e enviar para a `develop`.
- Rota: só docs (planejador → plano → documentador → revisor → PR)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, árvore limpa, plugins iguais à tabela |
| planejador | concluída | Áreas afetadas: docs; sem perguntas |
| ⛔ Plano | concluída | Aprovado pelo usuário em 2026-12-23 |
| documentador | concluída | Template criado e seção `Tasks` no `CLAUDE.md` |
| revisor | concluída | Aprovado, sem problemas |
| PR | concluída | PR desta branch para a `develop` |

## Plano aprovado
1. Criar `.github/ISSUE_TEMPLATE/task.md`, com frontmatter `name: Task` e `about: Padrão para criar tasks do Quack Bot`, sem label nem prefixo de título, e as seções Descrição (comentário de orientação), Tarefas e Critérios de Aceitação (dois itens `- [ ]` com texto de exemplo em cada).
2. Adicionar ao `CLAUDE.md` a seção `## Tasks`, entre "Regra de trabalho" e "Esteira de desenvolvimento", indicando o template como padrão, as três seções em ordem e a mesma estrutura para issues criadas pela linha de comando. Manter CRLF.

Só dá para conferir na tela do GitHub depois do merge na `develop` (branch padrão): template em "New issue", seções e caixas clicáveis.

## Impacto nos dados
Nenhum.

## Design escolhido
Não se aplica.

## Qualidade (aplicadas / só listadas)
Não se aplica (rota só de docs).

## Arquivos alterados
- `.github/ISSUE_TEMPLATE/task.md` (novo)
- `CLAUDE.md`

## Testes
Sem `testador` nesta rota; o `revisor` confere o conteúdo.

## Revisão
Aprovado na primeira volta. Frontmatter, ausência de BOM, ordem das seções, sintaxe das caixas e CRLF do `CLAUDE.md` conferidos.

## Fora do escopo
| Etapa | Arquivo | Problema | Gravidade |
|---|---|---|---|
| planejador | `README.md` (linhas 4 a 6) | Lista `/hoje`, `/semana` e `!fifa`, não encontrados em `commands/` nem em `src/` | baixa |
