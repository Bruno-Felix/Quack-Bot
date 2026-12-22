---
paths:
    - 'commands/aniversario_bobo.py'
    - 'src/aniversario_bobo/aniversario_banco.py'
    - 'src/utils/bancos.py'
---

# Aniversários do Bobeira

**Arquivo:** `commands/aniversario_bobo.py` — Cog `AniversarioBobeira`
**Lógica/dados:** `src/aniversario_bobo/aniversario_banco.py`
**Banco:** `data/aniversario/aniversario_bobo.db` (`bancos.CAMINHO_ANIVERSARIO`)

Cadastro dos aniversários dos membros do servidor. O aviso diário é feito por outro Cog, documentado em [aniversario_alerta.md](aniversario_alerta.md).

## Schema

```sql
aniversario_bobo (
  id    TEXT PRIMARY KEY,   -- ID do usuário no Discord
  date  TEXT NOT NULL       -- 'dd/mm' como digitado
)
```

Funções de banco (`async`, todas com `try/except`, que **apenas registram o erro no log**):

| Função | SQL |
|---|---|
| `salvar_aniversarios(user_id, date)` | `INSERT OR REPLACE` (cria ou substitui) |
| `editar_aniversario(user_id, new_date)` | `UPDATE` (não usada) |
| `listar_aniversarios()` | `SELECT id, date`. Retorna `[]` em caso de erro |
| `deletar_aniversario(user_id)` | `DELETE` |

`normalize_discord_user_id(valor)` aceita só dígitos (`1288260951606431744`) ou uma menção (`<@123>` / `<@!123>`). Qualquer outro valor gera `ValueError` com uma mensagem explicativa.

---

## `/adicionar_aniversario data [id_usuario]`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `data` | str | formato `dd/mm`, validado com `datetime.strptime(data, "%d/%m")` |
| `id_usuario` | str opcional | ID ou menção de **outro** usuário |

**Resposta:** efêmera.

1. Data inválida → embed vermelho "Formato de data inválido! 🎂".
2. Se veio `id_usuario`, ele é normalizado (inválido → embed "ID inválido! 🎂"). Sem `id_usuario`, usa quem chamou o comando.
3. `salvar_aniversarios`: o cadastro é **criado ou sobrescrito**, então o mesmo comando serve para editar.
4. Embed verde "Aniversário salvo! 🎂" com o `display_name` do usuário, se ele estiver no cache, ou `ID: …`.

Qualquer membro pode cadastrar ou alterar o aniversário de qualquer outro.

## `/remover_aniversario`

Remove **apenas o aniversário de quem chamou**. **Resposta:** efêmera.

- Se existe cadastro → `deletar_aniversario` e embed "Aniversário removido! 🎂".
- Se não existe → embed laranja "Nenhum aniversário encontrado! 🎂".

## `/listar_aniversarios`

**Resposta:** pública.

1. Lê todos os registros. Vazio → embed "Nenhum aniversário encontrado! 🎂".
2. Ordena pela data (`strptime("%d/%m")`, ou seja, por mês e dia).
3. Uma linha por pessoa: `- **dd/mm:** {display_name ou ID: …}`. O nome vem do cache (`bot.get_user`, que depende do intent `members`).
4. Embed azul "Lista de Aniversariantes 🎂".

---

## Pontos de atenção

- **29/02 é rejeitado:** `strptime` sem ano usa 1900, que não é bissexto.
- **A data não é normalizada:** `5/3` passa na validação e é salva como `5/3`, mas o alerta compara com `05/03`, então o aniversário **nunca é anunciado**.
- **Sem permissão** para alterar o aniversário de outra pessoa via `id_usuario`.
- Falhas de banco são silenciosas: o usuário recebe "salvo com sucesso" mesmo se o `INSERT` falhar.
- A descrição do embed da lista tem limite de 4096 caracteres; não há paginação.
- O `for ... else` em `listar_aniversarios` sempre executa o `else`, porque não há `break`. Funciona, mas é enganoso.
