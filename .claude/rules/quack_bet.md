---
paths:
    - 'commands/quack_bet.py'
    - 'src/quack_bet/quack_banco.py'
    - 'src/utils/bancos.py'
    - 'src/utils/clubes_br.py'
    - 'src/data/times_br.json'
    - 'src/data/times_br_2027.json'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
---

# Quack Bet (Brasileirão) — Consulta

**Arquivo:** `commands/quack_bet.py` — Cog `QuackBet`
**Lógica/dados:** `src/quack_bet/quack_banco.py` · banco `data/quack_bet/quack_bet_2027_br.db` (`bancos.CAMINHO_QUACK_BET`)

Este Cog expõe os comandos de **consulta** do Quack Bet. A operação (catalogar, postar, fechar, pontuar) está em [quack_bet_aposta.md](quack_bet_aposta.md), que também descreve o fluxo completo e o schema.

## Inicialização

`QuackBet.__init__` chama `quack_banco.setup_quack_bet_database()`, que cria (se não existirem) as tabelas `usuarios`, `jogos` e `palpites`. Por isso o Cog `QuackBetApostas` depende deste ter sido carregado.

---

## `/proximos_jogos`

Mostra os próximos jogos cadastrados.

**Parâmetros:** nenhum.
**Resposta:** pública (`defer()` + `followup`).

### Fluxo

1. `quack_banco.get_proximos_jogos(limite=15)`:
   ```sql
   SELECT partida_id, partida_data, clube_casa, clube_visitante
   FROM jogos
   WHERE partida_data >= :agora
   ORDER BY partida_data ASC
   LIMIT 15
   ```
   `:agora` = `datetime.now().isoformat(sep=" ", timespec="seconds")` → `YYYY-MM-DD HH:MM:SS`. A comparação é **lexicográfica** sobre texto, o que funciona porque o formato é ordenável.
2. Não filtra por status: aparecem jogos em qualquer status, desde que a data seja futura. Isso inclui jogos arquivados (status 4) com data futura.
3. Para cada jogo, a temporada é o ano de `partida_data` (`temporada_do_jogo`), e o título vem de `clubes_br.titulo_confronto` (cadastro daquela temporada; clube ausente vira `Clube {id}` e emoji vazio é omitido).
4. Monta um embed `Quack Bet • Próximos Jogos <:brasileirao:…>` com cor aleatória; um campo por jogo:
   - nome: `{emoji} {Casa} x {Visitante} {emoji}`
   - valor: `partida_data` como está no banco.
5. Sem jogos → campo "Sem jogos agendados".

---

## `/ranking_quack_bet tipo`

Ranking geral dos usuários.

**Parâmetros:**

| Nome | Tipo | Valores |
|---|---|---|
| `tipo` | Choice | `Acertos` (`acertos`) · `Pontos` (`pontos`) |

**Resposta:** pública.

### Fluxo

1. `quack_banco.get_ranking(tipo)`:
   - `pontos` → `SELECT id, pontos FROM usuarios ORDER BY pontos DESC`
   - `acertos` → `SELECT id, acertos FROM usuarios ORDER BY acertos DESC`
   - Sem critério de desempate.
2. Lista vazia → `🦆 Ainda não há patos no lago.`
3. Para **cada** usuário, `bot.fetch_user(id)` (chamada à API do Discord) para obter `display_name`.
4. Cada linha: `{posição:>2}º {nome:<20}{valor arredondado:<6} {Pontos|Acertos} {medalha}` (inteiros; com a regra de faixas os pontos são sempre múltiplos de 50).
   - Medalhas: 👑 1º, 🥈 2º, 🥉 3º.
5. As linhas são divididas em três blocos ```` ```diff ```` na descrição do embed:
   - top 3
   - 4º ao 10º
   - 11º em diante
6. Título e rodapé: `Quack Bet • Ranking por Pontos 🦆` ou `… por Acertos 🦆`.

### Regras de negócio

- `usuarios` só contém quem já teve palpite registrado (o usuário é criado no fechamento dos palpites).
- Pontos são `REAL` no banco, mas com a regra de faixas são sempre inteiros; acertos são inteiros. Ver a fórmula em [quack_bet_aposta.md](quack_bet_aposta.md#pontuação).

---

## Pontos de atenção

- `get_proximos_jogos` usa `datetime.now()` **sem fuso**. Em servidor UTC, jogos que já começaram (até 3 h antes) ainda aparecem como "próximos".
- `/ranking_quack_bet` faz um `fetch_user` por usuário, sem `try/except`: um usuário apagado derruba o comando, e rankings grandes ficam lentos.
- A descrição do embed tem limite de 4096 caracteres; com muitos usuários o envio falha. Blocos vazios (menos de 4 ou 11 usuários) aparecem como blocos de código vazios.
- `/proximos_jogos` mostra o horário do banco mesmo quando a ESPN ainda não o confirmou (horários provisórios), sem indicar isso.
- A anotação de tipo de `proximos_jogos` está como `discord.Integration` (deveria ser `Interaction`); não afeta a execução.
