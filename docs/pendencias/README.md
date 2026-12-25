# Pendências

Bugs, riscos e melhorias encontrados fora do escopo de uma task e que ainda não viraram issue. Cada pendência é um arquivo desta pasta.

- **Entram** no fim da `/nova-feature`, quando o usuário prefere não tratar o achado na hora.
- **Saem** quando viram issue, são resolvidas ou são descartadas. O histórico fica no git. Fora da `/nova-feature`, commits que só mexem nesta pasta vão direto na `develop`, sem task nem PR.
- **Para conversar sobre elas**, use `/pendencias`.

## Formato

Nome do arquivo: o problema em poucas palavras, sem acentos (`voto-tierlist-sem-resposta.md`).

```markdown
# <o problema, em uma frase>
- Tipo: bug | risco | melhoria | dívida técnica | documentação
- Gravidade: alta | média | baixa
- Origem: <task ou execução>, DD/MM/AAAA
- Onde: `<arquivo>`, <função ou trecho>

**O que acontece:** <comportamento atual>

**Quando acontece:** <condição ou passos para reproduzir>

**Impacto:** <quem é afetado e como>

**Sugestão:** <caminho provável, sem compromisso>
```

- **Alta:** perde ou corrompe dados, para uma função principal ou tem data para virar problema.
- **Média:** falha em situação plausível ou deixa alguém sem resposta.
- **Baixa:** incômodo pequeno, caso raro ou limpeza.

Cite a função, não o número da linha, que muda com o tempo. Achados com a mesma causa ficam no mesmo arquivo. O que não foi confirmado no código deve dizer isso.
