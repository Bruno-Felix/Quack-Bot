# Marcar na tabela da projeção os times que estão no tier da votação atual
- Data: 2026-12-28 · Issue: #51 · Branch: Bruno-Felix/marcar-na-tabela-da-projecao-os-times-que-estao
- Pedido: marcar em `/projecao` (2027 em diante) os times cuja posição real está na faixa do tier da tierlist em vigor, com total de acertos e legenda curta (texto completo na issue #51)
- Rota: site (designer-site → dev-site → guardiao-dados, analista-qualidade e testador → documentador → revisor → PR); sem dev-bot

## Etapas
| Etapa | Estado | Resultado |
|---|---|---|
| Preparação | concluída | Branch da worktree do Orca, sem alterações pendentes; plugins conferem |
| Planejador | concluída | Plano pronto; área afetada: site |
| ⛔ Entrevista | concluída | 1 rodada; o usuário confirmou a lista de assumidos |
| Guardião de dados (plano) | concluída | LIBERADO, sem condições |
| ⛔ Plano e dados | concluída | Usuário aprovou o plano; nenhuma autorização de dados necessária |
| Designer do site | concluída | 3 opções. Sem artefatos publicados (ferramenta ausente na sessão); o orquestrador gerou as maquetes em HTML no chat do Orca e as conferiu no navegador |
| ⛔ Design | concluída | Usuário escolheu a C (nome do time em peça verde e total em placa) |
| dev-site | concluída | Opção C implementada em 5 arquivos do site; `rotas.py` não mudou |
| Guardião de dados (diff) | concluída | LIBERADO |
| Analista de qualidade | concluída | 2 sugestões, ambas para aplicar |
| Testador | concluída | 12 itens passaram; 1 falha visual menor (barra de rolagem no desktop por 1 px) |
| Correções, volta 1 de 2 (dev-site) | concluída | Barra de rolagem (margem de `.peca-tier`, 6 px de folga), Q1 e Q2 |
| Guardião e testador (2ª vez) | concluída | LIBERADO; testes passaram sem falhas |
| Documentador | concluída | `site.md`, `quack_tierlist.md` e `README.md`; nenhuma pendência resolvida |
| Revisor | concluída | APROVADO |
| PR | concluída | #52, para a `develop` |
| Pendências | concluída | Nenhum achado novo nesta execução |

## Decisões da entrevista
Sem perguntas em aberto. O usuário confirmou todos os itens abaixo ("Está certo").

| Decisão | Escolha | Origem |
|---|---|---|
| Onde a marca aparece | Só na tabela de `/projecao`; card da tierlist, página do time e "Votos" não mudam | assumida, confirmada |
| Visual | O da página "Votos" (fundo verde e visto) mais texto para leitor de tela; ponto exato na linha fica para o design | assumida, confirmada |
| Total e legenda | Junto da tabela, "8 de 20 times no tier"; com zero acertos, "0 de 20 times no tier" | assumida, confirmada |
| Sem marcas ainda | Nenhum aviso explicando a ausência | assumida, confirmada |
| Votação aberta | Não muda nada; vale a última fechada | assumida, confirmada |
| Empate na tabela | Vale a posição da coluna `#` | assumida, confirmada |
| Fim do campeonato | Marcas continuam, com a tabela final | assumida, confirmada |
| Ordenação | Sem coluna nova nem ordenação por "está no tier" | assumida, confirmada |
| API | `/api/projecao` e `/api/projecao/{clube_id}` de 2027 informam o acerto; a primeira traz o total; `/api/2026/...` não muda | assumida, confirmada |
| Atraso | Até `SITE_CACHE_SECONDS` | assumida, confirmada |
| Discord | Nenhum comando muda | assumida, confirmada |

## Plano aprovado
**Regra:** tier na última tierlist fechada igual ao tier da posição real (coluna `#`). De 2027 em diante, com tierlist fechada e os 20 times com ao menos um jogo com placar. Sem isso, nenhuma marca, total, legenda ou aviso.

**Áreas afetadas:** site. **Bot:** nenhuma mudança (`marcas.tiers_da_tabela` já dá o tier real e devolve `None` enquanto faltar time jogar).

| Arquivo | Mudança |
|---|---|
| `src/site/consultas_projecao.py` | Em `get_projecao`, a partir de `PRIMEIRA_TEMPORADA_VOTOS`, comparar o `tier` de cada time com `tiers_da_tabela(partidas)` e preencher `no_tier` (`true`/`false`, ou `null` sem marcas) e `acertos_servidor` (número ou `null`). O total é a contagem dos times marcados. Em 2026, não acrescentar os campos |
| `src/site/templates/projecao.html` | Na tabela principal, marcar as linhas com `no_tier`, com texto para leitor de tela. Total e legenda só quando `acertos_servidor` existir e não for `null`. Manter os `data-valor` da ordenação |
| `src/site/templates/_macros.html` | Receber o macro `sinal`, hoje em `votos.html` |
| `src/site/templates/_acerto_estilo.html` (novo) | Estilos do sinal, do fundo verde (claro e escuro) e do texto para leitor de tela, hoje restritos a `.votos` |
| `src/site/templates/votos.html` | Usar o macro e os estilos compartilhados, sem mudança visual |

`src/site/rotas.py` não muda. Docs: `.claude/rules/site.md` e `.claude/rules/quack_tierlist.md` (o arquivo novo entra no `paths:` deste). Sem comandos nem tarefas agendadas.

**Como verificar** (em cópia temporária, sem importar `main.py`; banco de 2027 fictício só na cópia):
1. Limites: times em 3º, 4º, 8º, 9º, 13º, 14º, 18º e 19º dentro e fora do tier.
2. Time com posição projetada ou simulada no tier, mas a real não: sem marca.
3. `acertos_servidor`, número da página e linhas marcadas iguais, inclusive com 0.
4. Com um único votante, total igual aos acertos verdes dele em "Votos".
5. Votação aberta não muda nada; ao fechar, as marcas seguem a nova tierlist.
6. Sem marcas: sem tierlist fechada, 19 times tendo jogado, pré-temporada e sem jogos. Página 200, sem marca, total ou legenda.
7. Ordenar por todas as colunas, nos dois sentidos: marcas nos mesmos times.
8. Capturas claro/escuro, desktop/celular; entendida sem a cor; "Votos" igual a antes.
9. 2026: comparar antes e depois `/2026/projecao` (ignorando espaços), `/api/2026/projecao` e `/api/2026/projecao/{clube_id}`.
10. Hash dos arquivos em `data/` igual antes e depois.

**Riscos:** mudança em "Votos" ao compartilhar estilos; verde sobre verde nos selos dos Tiers 1 e 2; marca escondida pela rolagem lateral no celular; um time sem jogar segura todas as marcas; caches separados de "Projeção" e "Votos".

## Impacto nos dados
Guardião (plano): **LIBERADO**, sem condições, backup ou autorização necessária. Só leitura (`mode=ro`) das tabelas já consultadas, sem SQL novo.

A conferir no diff: `get_projecao` em somente leitura e sem SQL novo; `marcas.py`, `projecao.py`, `tierlist_banco.py` e `bancos.py` intactos; APIs de 2026 iguais; nenhum arquivo novo ou alterado em `data/`.

Hashes SHA-256 (início) antes do desenvolvimento: `quack_bet_2026_br.db` `d4aa4360fe99` · `quack_bet_2026_br_tierlist.db` `8955922da8ab` · `quack_bet_2026_copa.db` `a5fbb0458676`
## Design escolhido
**Opção C**, sem alterações. Maquete local `issue51-opcao-c.html`, na pasta do chat do Orca (sem link publicado).

- **Célula do time:** o link recebe `class="confronto peca-tier"`, com escudo, nome, sinal e texto oculto "no tier". CSS: `.peca-tier { background: var(--voto-agora); border-radius: 8px; padding: 4px 8px; margin: -4px -8px; }`, com os escudos alinhados aos das linhas sem marca. (No design, a margem direita era 0; mudou na volta 1 por causa da barra de rolagem.)
- **Total:** placa com fundo `--voto-agora`, raio de 14 px e padding de 12 px 16 px; número de 32 px e peso 700, seguido de "de 20 times no tier".
- **Legenda:** "Posição atual na faixa do tier dado pelo servidor", com o sinal na frente; ao lado da placa e, no celular, embaixo.
- **Lugar:** dentro do card, acima e fora de `.tabela-wrap`, para não rolar com a tabela.
- **Condição:** `acertos_servidor` definido e não nulo (zero aparece). Sem isso, nada é gerado, nem o include de estilos.
- **Estilos compartilhados:** `_acerto_estilo.html` com `--tinta-agora`, `--voto-agora`, `.sinal`, `.sinal svg`, `.sinal.agora` e `.so-leitor`, sem o prefixo `.votos`; em `votos.html`, incluído antes do `<style>` da página, para `.peca .sinal` (15 px) continuar valendo.
- **Rolagem:** `.tabela-wrap { position: relative; }` em `projecao.html`, por causa do `.so-leitor`.
## Qualidade (aplicadas / só listadas)
- **Aplicadas:** Q1, retorno antecipado em `marcar_no_tier`; Q2, comentário do macro `sinal` diz onde ficam as cores de "fech" e "serv".
- **Só listadas:** nenhuma.
## Arquivos alterados
- `src/site/consultas_projecao.py`: `marcar_no_tier` (nova), usada por `get_projecao` a partir de 2027
- `src/site/templates/projecao.html`: peça verde no time, placa do total e legenda
- `src/site/templates/_macros.html`: macro `sinal`, vindo de `votos.html`
- `src/site/templates/_acerto_estilo.html` (novo): estilos compartilhados do acerto
- `src/site/templates/votos.html`: usa o macro e os estilos compartilhados
- `.claude/rules/site.md`, `.claude/rules/quack_tierlist.md` e `README.md`: documentação
## Testes
Em cópias temporárias, com banco de 2027 fictício. Resultado final: **passou**.

- Limites das faixas, posição real (e não a projetada ou simulada), total igual às linhas marcadas (inclusive 0) e votante único igual a "Votos".
- Votação aberta não muda nada; a fechada troca as marcas depois do cache.
- Sem tierlist, sem jogos, pré-temporada e 18 ou 19 times com jogo: página 200, sem marca, placa nem legenda.
- Reordenação nas 12 colunas, nos dois sentidos: marcas nos mesmos times.
- Claro e escuro em 1280, 390, 360 e 320 px: peça sem corte, escudos alinhados, página sem rolagem lateral.
- "Votos" idêntica ao HEAD pixel a pixel; páginas e APIs de 2026 iguais ao HEAD; hashes de `data/` iguais e nenhum banco novo.
- **Corrigido na volta 1:** barra de rolagem na tabela no desktop, por 1 px. Agora há de 4,6 a 6,6 px de folga.

**Não testado:** fontes de outros sistemas (mais largas poderiam trazer a barra de volta), Firefox, Safari, aparelhos físicos, leitor de tela real e produção (banco real de 2027 e ESPN).
## Revisão
**APROVADO.** Um único apontamento, menor e já corrigido: a margem de `.peca-tier` neste registro.

## Fora do escopo
Nenhum achado novo. O guardião citou um que já está documentado em `docs/pendencias/projecao-trata-erro-do-banco-como-sem-jogos.md`.
