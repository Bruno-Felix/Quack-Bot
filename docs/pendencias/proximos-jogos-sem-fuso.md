# `/proximos_jogos` compara a data com a hora do servidor, sem fuso
- Tipo: bug
- Gravidade: média
- Origem: #39, 26/12/2026
- Onde: `src/quack_bet/quack_banco.py`, `get_proximos_jogos` (`datetime.now()` sem `ZoneInfo`)

**O que acontece:** a hora atual vem do relógio do servidor, mas `partida_data` está no horário de Brasília.

**Quando acontece:** quando o servidor roda em UTC. O fuso da Square Cloud não foi confirmado.

**Impacto:** os jogos somem da lista 3 horas antes de começar. O `.claude/rules/quack_bet.md`, em "Pontos de atenção", descreve o efeito ao contrário: diz que jogos já iniciados continuam aparecendo.

**Sugestão:** usar a hora de Brasília, como `get_jogos_postagem` já faz, e corrigir o doc.
