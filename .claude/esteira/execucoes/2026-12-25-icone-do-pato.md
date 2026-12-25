# Adicionar ícone do pato na aba do navegador do site
- Data: 2026-12-25 · Issue: #33 · Branch: Bruno-Felix/adicionar-icone-do-pato-na-aba-do-navegador-do-s
- Pedido: declarar no `<head>` de `src/site/templates/base.html` um ícone SVG embutido com o emoji 🦆 (`<link rel="icon" href="data:image/svg+xml,...">`), sem arquivo de imagem nem rota nova, e atualizar `.claude/rules/site.md`.
- Rota: site, sem design. guardiao-dados (plano) → ⛔ plano → dev-site → conferências → documentador → revisor → PR

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Branch da worktree, sem alterações pendentes |
| planejador | concluída | Área: site (sem design) |
| guardiao-dados (plano) | concluída | LIBERADO |
| ⛔ Plano | concluída | Aprovado pelo usuário em 2026-12-25 |
| dev-site | concluída | Uma linha em base.html |
| guardiao-dados (diff) | concluída | LIBERADO, antes e depois da correção |
| analista-qualidade | concluída | 0 sugestões |
| testador | concluída | 1ª vez: falhou (pato cortado na direita). Depois da correção: passou |
| dev-site (correção 1 de 2) | concluída | Texto do SVG centralizado |
| documentador | concluída | Parágrafo "Ícone da aba" em site.md |
| revisor | concluída | APROVADO |
| PR | concluída | PR #34, aberto para a develop |

## Plano aprovado
Uma linha no `<head>` de `src/site/templates/base.html`, logo depois do `<title>`:

```html
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🦆</text></svg>">
```

- **Correção depois do teste:** o `<text>` ganhou `x=%2250%22 text-anchor=%22middle%22`, porque o pato saía cortado na direita e o plano pede que apareça inteiro.
- As aspas internas ficam como `%22` para não fechar o `href`. Todos os templates de página, inclusive `erro.html`, estendem `base.html`, e o código não define CSP.
- Depois, o `documentador` registra o ícone em `.claude/rules/site.md`.
- Verificação: subir só o site com `criar_app` e um bot falso, sem importar `main.py`; abrir `/`, `/2026`, `/copa` e `/2026/jogo/0` e conferir um único `<link rel="icon"`, nenhum pedido a `/favicon.ico`, o pato inteiro ao abrir o `href` e o visual igual ao de antes.
- Riscos: o desenho depende da fonte de emoji do sistema; navegador sem suporte a favicon SVG continua pedindo `/favicon.ico`; cache do ícone antigo.

## Impacto nos dados
LIBERADO, sem condições. Nenhum banco é acessado pela mudança. No teste, não carregar os Cogs nem criar os bancos de 2027.

## Design escolhido
Não se aplica (sem design).

## Qualidade (aplicadas / só listadas)
Nenhuma sugestão.

## Arquivos alterados
- `src/site/templates/base.html`
- `.claude/rules/site.md`

## Testes
- Um único `<link rel="icon">` em `/`, `/2026`, `/copa` e `/2026/jogo/0` (página de erro): passou.
- Nenhum pedido a `/favicon.ico` no log do servidor nem erro no console; a versão antiga, usada como controle, pedia e recebia 404: passou.
- Pato inteiro em 16, 32 e 128 px: passou depois da correção (antes, o desenho ia até x=106 num quadro de 100).
- Visual idêntico ao anterior em 1280 px e 390 px: passou.
- Não testado: o ícone na aba real, Firefox, Safari, outros sistemas e produção.

## Revisão
APROVADO, sem problemas.

## Fora do escopo
### Endereços que não existem e o aviso de limite de acessos aparecem em texto puro
- Tipo: melhoria
- Gravidade: baixa
- Onde: `src/site/rotas.py`, `criar_app`; `src/site/protecao.py`, `limitar_acessos`

**O que acontece:** Uma URL sem rota recebe o 404 padrão do aiohttp, e o excesso de acessos recebe um 429, ambos em texto puro. Essas respostas não usam `erro.html`, então ficam sem o visual do site e sem o ícone.
**Quando acontece:** Ao abrir, por exemplo, `/qualquer-coisa`, ou ao passar de `SITE_LIMITE_POR_MINUTO` acessos por minuto.
**Impacto:** O visitante vê uma mensagem sem menu nem link para voltar, e o navegador ainda pode pedir `/favicon.ico` nesses casos. A página de erro citada na issue (jogo, jogador, time ou temporada inexistente) não é afetada.
**Sugestão:** Tratar o 404 de rota inexistente num middleware que use `erro.html`, mantendo JSON para `/api`, e avaliar o mesmo para o 429.
- Etapa: planejador
- Destino: task #35

### A ordem dos líderes empatados muda entre reinícios do bot
- Tipo: bug
- Gravidade: baixa
- Onde: `src/site/consultas.py`, `get_liderancas` (laço `for user_id in trecho["lideres"]`)

**O que acontece:** a lista é montada iterando um `frozenset`, e a ordenação por `(-dias, -vezes)` não desempata. Dois processos com o mesmo código e o mesmo banco devolveram `lideranca.todos` em ordens diferentes em `/api/2026/ranking`.
**Quando acontece:** há jogadores empatados em dias e vezes na liderança, e o bot reinicia.
**Impacto:** quem consome a API vê a ordem mudar. Pela leitura do código, as cores dos líderes também podem trocar se dois que lideraram sozinhos empatarem, mas isso não foi observado.
**Sugestão:** acrescentar `user_id` como último critério da ordenação.
- Etapa: testador
- Destino: documentada em docs/pendencias/lideranca-com-empate-muda-de-ordem.md (já existia)
