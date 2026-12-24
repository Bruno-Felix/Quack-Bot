# Aniversário salvo como `5/3` nunca é anunciado, e 29/02 é recusado
- Tipo: bug
- Gravidade: média
- Origem: lista de pendências do usuário, 24/12/2026
- Onde: `commands/aniversario_bobo.py`, `adicionar_aniversario`; `commands/aniversario_alerta.py`, `check_aniversarios`

**O que acontece:** O cadastro aceita `5/3` e salva exatamente esse texto, mas o alerta procura `05/03`. Além disso, `29/02` é recusado como data inválida, porque a validação não informa o ano e o Python assume 1900, que não é bissexto.

**Quando acontece:** Ao cadastrar uma data sem o zero à esquerda ou o dia 29 de fevereiro. Na cópia local do banco, de 10/12/2026, as 53 datas estão no formato certo.

**Impacto:** A pessoa recebe "Aniversário salvo!", mas o aviso nunca sai. Quem nasceu em 29/02 não consegue se cadastrar.

**Sugestão:** Salvar a data já convertida para `dd/mm` e validar com um ano bissexto fixo. Decidir também em que dia anunciar 29/02 nos anos comuns.
