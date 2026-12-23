# Esteira orquestrada: da issue ao PR

- Data: 2026-12-23
- Situação: aprovado e implementado; falta validar de ponta a ponta pelo Orca

## Objetivo

Escolher uma issue no Orca e receber um PR pronto para revisar, consultando o usuário só no plano, no design e em mudanças de dados.

Hoje a `/nova-feature` segue quase a mesma sequência para qualquer pedido, um agente por vez, não lê a issue, não retoma execuções interrompidas e termina sem PR.

**Fica como está:** os 9 subagentes, os hooks de proteção, a regra do plano aprovado e o merge manual.

**Não pode acontecer:** token de produção na worktree, escrita nos bancos originais, merge ou deploy automático.

## Fluxo

```
Issue → Orca cria a worktree → script prepara → agente roda /nova-feature <nº> → PR → merge do usuário
```

## 1. Orca (`orca.yaml`, novo, na raiz)

```yaml
scripts:
  setup: |
    python .claude\esteira\preparar_worktree.py
setupAgentStartupPolicy: wait-for-setup
issueCommand: |
  /nova-feature {{issue}}
```

- `setup` é o Script de Configuração. No Windows, o Orca o executa como `.cmd`.
- `wait-for-setup` faz o agente esperar o script terminar com sucesso.
- `issueCommand` é o que inicia a esteira. `{{issue}}` é o número da issue.

## 2. Script de preparação (`.claude/esteira/preparar_worktree.py`, novo)

Usa `ORCA_ROOT_PATH` (projeto principal) e `ORCA_WORKTREE_PATH` (worktree nova):

1. Para com erro se faltar uma das variáveis ou se as duas apontarem para a mesma pasta.
2. Copia os `.db` de `data/` para a worktree, abrindo os originais em modo somente leitura. Não sobrescreve cópia existente.
3. Copia `.claude/settings.local.json`, se existir, para manter as permissões já dadas pelo usuário.
4. **Não copia o `.env`** e avisa isso no final.

Não instala dependências: as worktrees usam o mesmo Python do projeto principal.

O testador continua usando suas próprias cópias no scratchpad.

## 3. Orquestrador (`.claude/skills/nova-feature/SKILL.md`, reescrito)

**Entrada:** número de issue (`26` ou `#26`, lida com `gh issue view`) ou texto livre, como hoje. A issue descreve o pedido; ela não autoriza mudança de dados nem dispensa aprovações.

**Triagem:** o `planejador` indica no plano as áreas afetadas, e o orquestrador monta a rota:

| Área afetada | Agentes |
|---|---|
| Só docs ou `.github/` | planejador → ⛔ → documentador → revisor |
| Bot | planejador → guardião (plano) → ⛔ → dev-bot → conferências → documentador → revisor |
| Site | planejador → guardião (plano) → ⛔ → designer-site ⛔ → dev-site → conferências → documentador → revisor |
| Bot e site | igual à do site, com dev-bot antes de dev-site |

- O `designer-site` só entra quando a aparência muda.
- A rota aparece na aprovação do plano, então o usuário pode corrigi-la.
- Se o diff tocar uma área fora da rota, o orquestrador acrescenta os agentes que faltam.

**Conferências em paralelo:** `guardiao-dados` (diff), `analista-qualidade` e `testador` rodam juntos. O orquestrador junta os problemas e os envia ao dev de uma vez. Depois da correção, o testador e o guardião conferem de novo. No máximo 2 voltas; depois disso, para e pergunta.

**Aprovações do usuário:**

| Quando | O que acontece |
|---|---|
| Plano | Sempre para |
| Design | Para se houver mudança visual |
| Dados | Para se houver mudança de schema, dados, nome de banco ou pontuação |
| Qualidade | Não para. Aplica o que não muda comportamento e está nas linhas alteradas; o resto vai listado no PR |

**Estado:** o registro em `.claude/esteira/execucoes/` ganha o número da issue, a rota e uma tabela de etapas (pendente, em andamento, concluída). Ao rodar de novo para a mesma issue, a esteira continua da primeira etapa não concluída.

**Final:** com testes e revisão aprovados, faz commit, push da branch e abre um PR para a `develop`, com `Closes #<nº>`, resumo, testes, o que não foi testado e itens fora do escopo. Sem assinatura do Claude. Se estiver na `develop`, cria uma branch antes de alterar arquivos. Sem issue, o PR sai sem o `Closes`.

## 4. Ajustes nos agentes

- `planejador`: informar as áreas afetadas.
- `documentador`: poder escrever em `.github/*.md`.
- `analista-qualidade`: marcar cada sugestão como "aplicar" ou "só listar".
- `CLAUDE.md`, `README.md` e `.claude/rules/README.md`: descrever a nova esteira.

Mudanças na própria esteira (`.claude/agents`, hooks, skill, `orca.yaml`) continuam feitas fora dela, com plano aprovado.

## Alternativas consideradas

| Opção | Vantagem | Desvantagem |
|---|---|---|
| **Orquestrador com rotas e os subagentes atuais (escolhida)** | Aproveita agentes e limites de escrita; aprovações numa conversa só | Uma issue por conversa |
| Uma sessão do Orca por agente | Cada agente visível separadamente | Mais custo e coordenação para tarefas pequenas |
| Script que executa os agentes em sequência | Ordem garantida por código | Difícil conversar e aprovar; não adapta a rota |

Várias issues ao mesmo tempo continuam possíveis: uma worktree para cada.

## Como validar

1. Rodar o script em uma worktree de teste: cópias criadas, originais inalterados (hash), `.env` ausente e segunda execução sem sobrescrever.
2. Conferir que o hook do `documentador` aceita `.github/ISSUE_TEMPLATE/task.md` e recusa `main.py`.
3. Resolver a #26 de ponta a ponta. Ela cobre só a rota de docs.
4. Validar conferências em paralelo e retomada na primeira task de bot.

## Implantação

O `orca.yaml` e a nova esteira precisam estar na `develop`, com push, antes de criar worktrees. A worktree atual da #26 foi criada antes disso e deve ser recriada.

A conferir na implementação: se o Orca desta máquina está configurado para usar o `orca.yaml` do repositório e se abre o agente com o `issueCommand`.
