---
paths:
    - 'commands/quack_bet.py'
    - 'src/quack_bet/quack_banco.py'
    - 'src/utils/bancos.py'
    - 'src/utils/clubes_br.py'
    - 'src/utils/datas.py'
    - 'src/data/times_br.json'
    - 'src/data/times_br_2027.json'
    - 'src/utils/rodadas_br.py'
    - 'src/data/rodadas_br_2027.json'
    - 'src/utils/triples_colors.py'
    - 'src/data/triples_colors.json'
    - 'src/quack_tierlist/ranking.py'
    - 'src/quack_tierlist/ranking_consulta.py'
    - 'src/quack_tierlist/tierlist_banco.py'
    - 'src/quack_tierlist/projecao.py'
    - 'src/quack_tierlist/marcas.py'
    - 'src/utils/links_site.py'
    - 'src/utils/texto.py'
---

# Quack Bet (Brasileirão) — Consulta

**Arquivo:** `commands/quack_bet.py` — Cog `QuackBet`
**Lógica/dados:** `src/quack_bet/quack_banco.py` · banco `data/quack_bet/quack_bet_2027_br.db` (`bancos.CAMINHO_QUACK_BET`)

Este Cog expõe os comandos de **consulta** do Quack Bet. A operação (catalogar, postar, fechar, pontuar) está em [quack_bet_aposta.md](quack_bet_aposta.md), que também descreve o fluxo completo e o schema.

## Inicialização

`QuackBet.__init__` chama `quack_banco.setup_quack_bet_database()`, que cria (se não existirem) as tabelas `usuarios`, `jogos` e `palpites`, e acrescenta a coluna `jogos.rodada` se ela faltar (ver [quack_bet_aposta.md](quack_bet_aposta.md#schema-quack_bet_ano_brdb)). Por isso o Cog `QuackBetApostas` depende deste ter sido carregado.

---

## `/proximos_jogos`

Mostra os próximos jogos cadastrados.

**Parâmetros:** nenhum.
**Resposta:** pública (`defer()` + `followup`).

### Fluxo

1. `quack_banco.get_proximos_jogos(limite=15)`:
   ```sql
   SELECT partida_id, partida_data, clube_casa, clube_visitante, status, rodada
   FROM jogos
   WHERE partida_data >= :agora
   ORDER BY partida_data ASC
   LIMIT 15
   ```
   `:agora` = `datetime.now().isoformat(sep=" ", timespec="seconds")` → `YYYY-MM-DD HH:MM:SS`. A comparação é **lexicográfica** sobre texto, o que funciona porque o formato é ordenável.
2. Não filtra por status: aparecem jogos em qualquer status, desde que a data seja futura. Isso inclui jogos arquivados (status 4) com data futura. O `status` só serve para calcular o `horario_confirmado` de cada jogo devolvido (ver [Horário confirmado](#horário-confirmado)).
3. Para cada jogo, a temporada é o ano de `partida_data` (`temporada_do_jogo`), e o título vem de `clubes_br.titulo_confronto` (cadastro daquela temporada; clube ausente vira `Clube {id}` e emoji vazio é omitido).
4. Monta um embed `Quack Bet • Próximos Jogos <:brasileirao:…>` com cor aleatória; um campo por jogo:
   - nome: `{emoji} {Casa} x {Visitante} {emoji}`
   - valor: `datas.formatar_data(partida_data, horario_confirmado)` (`src/utils/datas.py`) → `27/01/2027 16:00`, ou `27/01/2027 · horário a definir`. Com rodada gravada no jogo, `Rodada 5 · ` vem antes (`texto_com_rodada`; ver [quack_bet_aposta.md](quack_bet_aposta.md#rodada-do-jogo)).
5. Sem jogos → campo "Sem jogos agendados".

### Horário confirmado

`quack_banco.horario_confirmado(temporada, status, clube_casa, clube_visitante)` é a regra usada por este comando e pela página do jogo no [site](site.md). Só consulta a memória (não abre banco nem chama a ESPN).

- Devolve **falso** só para jogo com status 0, da temporada ativa (`TEMPORADA_QUACK_BET`) e com o confronto fora de `quack_banco.confrontos_confirmados` (os confirmados pela ESPN na última sincronização; IDs comparados como texto).
- Status 1 a 4 e outras temporadas sempre mostram dia e horário.
- Depois de reiniciar o bot, o conjunto começa vazio: todos os jogos com status 0 aparecem como "a definir" até a primeira sincronização dar certo (rotina das `:00`/`:30` ou `/catalogar_jogos`).
- Quem precisar da confirmação deve chamar a função, e não importar `confrontos_confirmados` pelo nome: o objeto é reatribuído a cada sincronização, e o nome importado ficaria com o conjunto antigo.

`datas.formatar_data(valor, horario_confirmado=True)` recebe `YYYY-MM-DD HH:MM:SS`. Valor fora desse formato volta como veio, e vazio vira `-`, qualquer que seja o segundo parâmetro.

---

## `/ranking_quack_bet tipo`

Ranking geral dos usuários.

**Parâmetros:**

| Nome | Tipo | Valores |
|---|---|---|
| `tipo` | Choice | `Acertos` (`acertos`) · `Pontos` (`pontos`) · `Tierlist` (`tierlist`) |

**Resposta:** pública.

`Tierlist` segue um caminho próprio ([abaixo](#ranking-da-tierlist)); o fluxo e as regras a seguir valem para Acertos e Pontos.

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

### Ranking da Tierlist

Acertos de tier somados por ciclo de votação, da temporada `bancos.TEMPORADA_TIERLIST`. As regras (ciclos, desempate, início x fim, encerramento e destaques) estão em [quack_tierlist.md](quack_tierlist.md#ranking-da-tierlist). Não usa a tabela `usuarios`.

1. `get_ranking_tierlist(TEMPORADA_TIERLIST)` roda em `asyncio.to_thread`. Com `sqlite3.Error`, o erro vai para o log e a resposta é "❌ Não consegui ler o ranking da Tierlist. Tente de novo em instantes."
2. Respostas em texto, sem embed:
   - sem votação fechada: "🦆 O ranking da Tierlist ainda não começou: não há votação fechada em {ano}."
   - algum time sem jogo com placar: "🦆 O ranking da Tierlist ainda não começou: ele aparece quando os 20 times tiverem jogado. Os votos já fechados estão guardados."
3. Nomes: só `guild.get_member` (sem `fetch_user`); quem não está no servidor é "Usuário desconhecido", como no site.
4. Embed `Quack Bet • Ranking da Tierlist 🦆` (título e rodapé), com cor aleatória. Cada linha é `{posição:>2}º {nome:<19} {total/máximo:<6} Acertos {medalha}`, nos mesmos três blocos (top 3, 4º ao 10º e o restante), sem os blocos vazios. A medalha segue a posição, então empatados repetem a mesma.
5. Abaixo da lista, quando se aplicam:
   - "⚠️ O ciclo da rodada N é parcial: já entra no total e muda a cada jogo." (sem rodada gravada, "da votação de {data}");
   - "⏳ Falta 1 placar / Faltam N placares para encerrar o ranking." (junto do aviso de parcial);
   - com a temporada encerrada, "🏆 Maior soma" e "🔮 Melhor previsão inicial", com os nomes e ", empatados" quando há mais de um;
   - "[Ver cada ciclo no site]({SITE_URL}/?tipo=tierlist)", só com `SITE_URL` começando por `http://` ou `https://` (`utils.links_site.link_site`).
6. Se a descrição passar de 4096 caracteres, a lista é cortada no fim e recebe "e mais N"; as notas são mantidas.

O início x fim não aparece no comando antes do encerramento.

---

## Pontos de atenção

- `get_proximos_jogos` usa `datetime.now()` **sem fuso**, mas `partida_data` está no horário de Brasília. Em servidor UTC, os jogos somem de `/proximos_jogos` 3 horas antes de começar. O fuso da Square Cloud não foi confirmado.
- Em Acertos e Pontos, `/ranking_quack_bet` faz um `fetch_user` por usuário, sem `try/except`: um usuário apagado derruba o comando, e rankings grandes ficam lentos.
- Em Acertos e Pontos, a descrição do embed tem limite de 4096 caracteres; com muitos usuários o envio falha. Blocos vazios (menos de 4 ou 11 usuários) aparecem como blocos de código vazios. A opção Tierlist corta a lista e não envia blocos vazios.
- Na opção Tierlist, só `sqlite3.Error` é tratado. Quanto aos pontos de atenção do cálculo (encerramento, ciclos que mudam), ver [quack_tierlist.md](quack_tierlist.md#pontos-de-atenção).
- **Horário provisório:** `/proximos_jogos` esconde o horário não confirmado, mas o filtro e a ordem continuam usando a `partida_data` do banco. O jogo some da lista quando o horário provisório passa (decisão).
- **Jogo adiado sem nova data** (status 0): a sincronização não altera o jogo e o banco guarda a data antiga, então ele aparece como "dia antigo · horário a definir", embora o dia também possa ter mudado. Com status 1 ou 2, ele é apagado (ver [quack_bet_aposta.md](quack_bet_aposta.md#jogos-adiados)) e some da lista.
- **Jogo com palpites encerrados e data adiada em até 5 dias** volta a aparecer em `/proximos_jogos`, sem indicar que os palpites fecharam. Nos status 1 e 2, a data aparece como certa, mesmo sem horário confirmado.
- A anotação de tipo de `proximos_jogos` está como `discord.Integration` (deveria ser `Interaction`); não afeta a execução.
