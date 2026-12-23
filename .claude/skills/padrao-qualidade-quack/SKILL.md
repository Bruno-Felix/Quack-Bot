---
name: padrao-qualidade-quack
description: Regras de qualidade de código (Clean Code e SOLID adaptados) do Quack Bot. Use ao analisar ou sugerir melhorias em código Python do bot ou do site.
user-invocable: false
---

# Padrão de qualidade do Quack Bot

Regras para analisar código do Quack Bot (Python, discord.py, aiohttp, Jinja2, SQLite cru). Elas valem **só para as linhas alteradas na execução atual**. Problemas em código que não foi tocado vão para "Fora do escopo".

## Princípios

| Código | Princípio | Regra no Quack Bot |
|---|---|---|
| SRP | Responsabilidade única | O Cog (`commands/`) só cuida do Discord: comando, defer, embed e resposta. Regra de negócio e SQL ficam em `src/<feature>/`. No site, `rotas.py` recebe a requisição e renderiza; as consultas ficam em `consultas*.py`. Uma função faz uma coisa. |
| OCP | Aberto/fechado | Regra que varia por temporada ou campeonato fica em dados ou configuração (como `FAIXAS_POR_TEMPORADA`), não em `if` espalhados. |
| DIP | Inversão de dependência (leve) | A lógica recebe dados prontos em vez de chamar API ou banco por conta própria, **quando isso deixa a função testável**. Não criar interfaces abstratas. |
| LSP/ISP | Substituição e interfaces | Só se aplicam quando houver herança. É raro aqui; não force. |
| NOM | Nomes | Nomes em português e descritivos, sem abreviações obscuras. Funções com verbo (`registrar_resultado`), booleanos como pergunta (`esta_aberto`). |
| FUN | Funções | Sinais de alerta: mais de ~40 linhas, mais de 3 níveis de aninhamento ou mais de 4 parâmetros. Prefira retorno antecipado (guard clause) a `if` aninhado. |
| DRY | Sem repetição | Lógica repetida em 2 ou mais lugares vira uma função. Repetição de 2 linhas triviais não conta. |
| MAG | Números mágicos | IDs de canal e emoji, limites, pontuações e horários viram constantes com nome no topo do módulo. |
| ERR | Erros | Nada de `except:` vazio nem de exceção engolida em silêncio. Registre com `print`/log e, quando fizer sentido, responda ao usuário no Discord. |
| SQL | Acesso a dados | Sempre parâmetros `?`. Nunca SQL montado com f-string a partir de entrada. Conexão sempre fechada (`try/finally` ou `with`). Siga o padrão `get_db_connection()` do projeto. |
| ASY | Async | Nada que bloqueie o event loop por muito tempo dentro de comando async (requisições `requests` longas, loops pesados) sem justificativa. |
| TPL | Templates | Lógica de apresentação nos templates Jinja e cálculo em Python. Reaproveite `_macros.html` e `_ordenavel.html`. |

## Contrapesos (KISS / YAGNI)

- **Não** sugerir ORM, camadas novas, classes abstratas, injeção de dependência formal, padrões "para o futuro" ou reescrita de módulos.
- **Não** sugerir mudar o padrão do projeto (SQL cru, um banco por feature, schema no `__init__` do Cog).
- Cada sugestão precisa melhorar o código **de hoje** e caber na mudança atual.
- Se uma regra entrar em conflito com a legibilidade, a legibilidade vence.

## Formato de cada sugestão

```
### [Q<n>] <título curto> — prioridade: alta | média | baixa
- Princípio: <código da tabela, ex.: SRP>
- Ação: aplicar | só listar
- Local: <arquivo>:<linha>
- Antes:
  <trecho>
- Depois:
  <trecho>
- Ganho: <o que melhora>
- Risco: <o que pode quebrar / nenhum>
```

No máximo **7 sugestões** por análise, ordenadas por prioridade. Prioridade alta é reservada para o que causa bug, vazamento de recurso ou risco de dados.
