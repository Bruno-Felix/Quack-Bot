# Ordenar os clubes da tierlist pelo nome, não pelo código do emoji
- Data: 2026-12-25 · Issue: #32 · Branch: Bruno-Felix/ordenar-os-clubes-da-tierlist-pelo-nome
- Pedido: em `commands/quack_tierlist.py`, `listar_clubes` e `embed_voto` ordenam pelo texto pronto, que começa com o emoji. Ordenar pelo nome do clube, sem diferenciar acentos nem maiúsculas, com a mesma regra nas duas funções.
- Rota: bot (planejador → guardiao-dados → plano → dev-bot → conferências → documentador → revisor → PR)

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Issue aberta, árvore limpa, plugins iguais à tabela |
| planejador | concluída | Áreas afetadas: bot; sem perguntas |
| guardiao-dados (plano) | concluída | LIBERADO |
| ⛔ Plano | concluída | Aprovado pelo usuário em 2026-12-25 |
| dev-bot | concluída | `commands/quack_tierlist.py` alterado conforme o plano |
| guardiao-dados (diff) | concluída | LIBERADO, sem condições para o deploy |
| analista-qualidade | concluída | 0 sugestões |
| testador | concluída | PASSOU (10 verificações) |
| documentador | concluída | Ordem alfabética registrada em `.claude/rules/quack_tierlist.md` |
| revisor | concluída | Aprovado, sem problemas |
| PR | concluída | #36, para a `develop` |

## Plano aprovado
Só `commands/quack_tierlist.py`:
1. Importar `unicodedata`.
2. Criar `nome_clube(clube_id, temporada=None)`: nome do cadastro ou `Clube {id}`. `texto_clube` passa a usá-la, sem mudar o texto exibido.
3. Criar `chave_nome_clube(clube_id, temporada)`: nome sem acentos (NFKD, sem combinantes) e com `casefold()`.
4. `listar_clubes` ordena os IDs por essa chave e depois monta os textos.
5. `embed_voto` troca só a `key` do `sorted` para `chave_nome_clube`.

`embed_tierlist` não muda. Docs: `.claude/rules/quack_tierlist.md`, na linha do `/tierlist_votar`, registra a ordem alfabética dos clubes de cada tier.

## Impacto nos dados
LIBERADO: nenhum banco, voto, ponto ou consenso afetado. Condições:
1. Usar `sorted()`, nunca `ids.sort()` (`listar_clubes` recebe a própria `self.pendente`).
2. Chave só na exibição, fora de `tierlist_banco.py` e `projecao.py`.
3. Testes sem `main.py`, sem instanciar o Cog nem chamar `setup()`, e sem abrir conexão pelo `tierlist_banco`.
4. Recomendado: bloquear `sqlite3.connect` no script de teste.

## Design escolhido
Não se aplica.

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão.

## Arquivos alterados
- `commands/quack_tierlist.py`
- `.claude/rules/quack_tierlist.md`

## Testes
PASSOU, em memória e com `sqlite3.connect` bloqueado:
- `embed_voto` e `listar_clubes`: Athletico-PR, Atlético-MG, Bahia, Bragantino, com os emojis, em qualquer ordem de entrada. A versão anterior dava Bahia, Bragantino, Atlético-MG, Athletico-PR.
- 20 clubes de 2026 e de 2027 em ordem alfabética; ID 999999 sai como `Clube 999999`, sem erro.
- Acentos e maiúsculas simulados: avaí, Ávila, Bahia.
- `VotoTierlistView.embed()`: ordem alfabética na escolha pendente e nos tiers escolhidos.
- `embed_tierlist` mantém a ordem recebida e as médias; `texto_clube` igual à versão anterior.
- `data/` sem alteração.

Não testado: Discord real (`/tierlist_votar` de ponta a ponta, voto público no canal, desenho dos emojis) e os comandos `/tierlist` e `/tierlist_fechar`, que dependem do banco.

## Revisão
APROVADO, sem problemas.

## Fora do escopo
### Os menus de voto e as mensagens usam regras de ordenação diferentes
- Tipo: dívida técnica
- Gravidade: baixa
- Onde: `src/quack_tierlist/tierlist_banco.py`, `get_clubes_temporada`

**O que acontece:** os menus ordenam pelo nome cru (`c[1]`), que diferencia acentos e maiúsculas. As mensagens agora ignoram as duas coisas.
**Quando acontece:** só se entrar no cadastro um clube cujo nome mude de posição por causa de acento ou maiúscula. Com os clubes de 2026 e 2027 as duas ordens são iguais.
**Impacto:** nesse caso, quem vota veria uma ordem no menu e outra na mensagem.
**Sugestão:** usar a mesma chave de ordenação nos dois lugares, em uma task própria, porque a #32 deixa os menus de fora.
- Etapa: testador
- Destino: documentada em docs/pendencias/menus-e-mensagens-ordenam-clubes-diferente.md
