# A aposta da Copa pede 8 classificados, mas o banco exige 12
- Tipo: bug
- Gravidade: baixa
- Origem: lista de pendências do usuário, 24/12/2026
- Onde: `src/quack_bet_copa/palpite_views.py`, `LIMITES`; `src/quack_bet_copa/quack_copa_banco.py`, `APOSTA_COPA_LIMITE`

**O que acontece:** O painel só deixa escolher 8 classificados. Ao salvar, `salvar_categoria_aposta_copa` recusa, porque espera 12. O site também usa 8.

**Quando acontece:** Em qualquer aposta nova dentro do prazo. Hoje não ocorre, porque o prazo terminou em 11/06/2026.

**Impacto:** Nenhum agora. Se o código for reaproveitado em outra Copa, ninguém conseguirá concluir a aposta.

**Sugestão:** Usar um limite só, definido no módulo do banco e importado pelo painel e pelo site.
