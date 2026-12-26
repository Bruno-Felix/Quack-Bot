---
name: grill-me
description: Entrevista o usuário em rodadas para fechar as decisões em aberto de um plano, pedido ou ideia antes de implementar. Use na etapa de plano da /nova-feature ou quando o usuário pedir "grill me", para ser questionado ou para testar um plano.
argument-hint: [plano, pedido ou ideia]
---

# /grill-me — perguntas antes do plano

Entreviste até que você e o usuário entendam a mesma coisa e nada importante fique assumido em silêncio.

## Quem faz o quê

- **Conversa principal, sem esteira:** faça tudo: investigue, pergunte, repita as rodadas e termine com o resumo das decisões.
- **`planejador`, na `/nova-feature`:** você não fala com o usuário. Monte a rodada, devolva-a ao orquestrador no formato do seu agente e pare. As respostas chegam na próxima mensagem.
- **Orquestrador da `/nova-feature`:** siga "Como perguntar" com as perguntas do `planejador`, sem criar nem responder nenhuma por conta própria.

## Como montar as rodadas

1. **Fatos são com você.** O que dá para descobrir no código, nos docs, no git ou na issue, descubra. Nunca pergunte isso nem o que o usuário já respondeu.
2. **Decisões são do usuário.** Monte a árvore de decisões: cada escolha abre as que dependem dela. Percorra os pontos que se aplicam ao pedido:
   - objetivo: que problema resolve e como saber que ficou bom;
   - comportamento: o que acontece no caso normal;
   - casos extremos: dado vazio, repetido ou atrasado, empate, API fora do ar, ação feita duas vezes;
   - quem pode usar e quem vê a resposta (pública ou só para a pessoa);
   - textos, nomes de comandos e onde a informação aparece;
   - dados: o que é gravado e o que acontece com os registros e temporadas que já existem;
   - limites: o que parece fazer parte do pedido, mas fica de fora.
3. **Só entra o que muda o resultado.** Se todas as respostas levam ao mesmo plano, não é pergunta. Detalhe interno de código (nome de função, organização) é decisão sua.
4. **Pergunte o que já pode ser respondido.** Uma pergunta que depende de outra ainda aberta fica para a rodada seguinte. Se houver mais de 4, comece pelas que mais mudam o plano.
5. **Depois das respostas, refaça a árvore.** Elas podem abrir decisões novas, dispensar outras ou contradizer algo já decidido. Aponte a contradição e pergunte.
6. **Acaba quando não há decisão em aberto.** Não invente pergunta para preencher rodada.

Cada pergunta tem:

- o contexto, com o que você encontrou no código, para ser entendida sozinha;
- de 2 a 4 opções concretas, com o que cada uma muda;
- a recomendada em primeiro lugar, com o motivo.

O que você decidiu sem perguntar, mas o usuário poderia querer diferente, vai na lista **Assumido**, uma linha por item.

## Como perguntar

1. Envie uma mensagem curta com o entendimento do pedido e a lista **Assumido**. Avise que dá para encerrar a qualquer momento respondendo "use as recomendadas".
2. Faça a rodada com `AskUserQuestion`, até 4 perguntas por vez, com "(Recomendado)" na primeira opção.
3. **Sem perguntas em aberto:** pergunte se o entendimento e a lista **Assumido** estão certos (confirmar ou corrigir). Se já houve rodada e a lista não mudou desde então, não pergunte de novo.
4. **"Use as recomendadas":** as perguntas restantes ficam com a recomendação, marcadas como assumidas, e a entrevista acaba. Decisão sobre dados existentes é exceção: continua precisando da resposta do usuário.
5. Sem resposta, espere. Silêncio não é aceite.

Responder à entrevista **não aprova o plano** nem autoriza mudança de dados. Essas aprovações vêm depois. Não implemente nada durante a entrevista.

## Resumo das decisões

```markdown
| Decisão | Escolha | Origem |
|---|---|---|
| <o que foi decidido> | <escolha> | usuário ou assumida |
```

---

Adaptada da skill *Grill Me* / *grilling*, de Matt Pocock (https://github.com/mattpocock/skills), sob licença MIT. O texto da licença está em `LICENSE`, nesta pasta.
