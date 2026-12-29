# O aviso no canal mostra o caminho do banco no servidor
- Tipo: melhoria
- Gravidade: baixa
- Origem: issue #56, 28/12/2026
- Onde: `src/quack_bet/resultados.py`, `_processar_jogo`; `commands/quack_bet_aposta.py`, `montar_embed_avisos` e `registrar_manual`

**O que acontece:** O texto da exceção entra no motivo do aviso ("erro ao gravar o resultado (...)") e vai para o canal, cortado só em 300 caracteres. No erro do SQLite ao anexar o banco, esse texto traz o caminho completo do arquivo.

**Quando acontece:** O banco da tierlist não existe ou não abre, passadas 2h30 do início do jogo. A resposta privada ao mod em `/registrar_resultado` leva o mesmo texto.

**Impacto:** Expõe a estrutura de pastas do servidor. Nenhum dado é afetado.

**Sugestão:** Mensagem genérica no canal e o detalhe só no log.
