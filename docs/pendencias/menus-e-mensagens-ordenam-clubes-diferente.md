# Os menus de voto e as mensagens usam regras de ordenação diferentes
- Tipo: dívida técnica
- Gravidade: baixa
- Origem: issue #32 (PR #36), etapa testador, 25/12/2026
- Onde: `src/quack_tierlist/tierlist_banco.py`, `get_clubes_temporada`

**O que acontece:** os menus de `/tierlist_votar` seguem a ordem de `get_clubes_temporada`, pelo nome cru (`c[1]`), que diferencia acentos e maiúsculas. As mensagens (escolha do voto e voto público) ordenam por `chave_nome_clube` (`commands/quack_tierlist.py`), que ignora as duas coisas.

**Quando acontece:** só se entrar no cadastro um clube cujo nome mude de posição por causa de acento ou maiúscula. Com os clubes de 2026 e 2027 as duas ordens são iguais.

**Impacto:** nesse caso, quem vota veria uma ordem no menu e outra na mensagem.

**Sugestão:** usar a mesma chave de ordenação nos dois lugares, em uma task própria, porque a #32 deixou os menus de fora. Ajustar só a exibição dos menus: `get_clubes_temporada` também alimenta `fechar_votacao`, e o último desempate de `calcular_consenso` (`src/quack_tierlist/projecao.py`) é pelo nome. Se a chave nova chegar a esse desempate ou aos nomes passados a ele, posição e tier gravados podem mudar. Pelo código atual, mudar só a ordem da lista devolvida por `get_clubes_temporada` não altera o consenso, porque `calcular_consenso` reordena os clubes (a ordem de entrada só contaria entre nomes idênticos).
