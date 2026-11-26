---
paths:
    - 'commands/social_links.py'
    - 'src/social_links.py'
    - 'src/data/social_links.json'
---

# Correção de Links de Redes Sociais

**Arquivos:** `commands/social_links.py` (só reexporta `setup`), `src/social_links.py` (Cog `SocialLinks`, `SocialLinkView`)
**Configuração:** `src/data/social_links.json`
**Variáveis (opcionais):** `SOCIAL_LINK_VIEW_TIMEOUT_SECONDS`, `SOCIAL_LINK_BINDING_TTL_SECONDS`, `SOCIAL_LINK_CLEANUP_INTERVAL_SECONDS`
**Banco:** nenhum (estado em memória)

Quando alguém posta um link do X/Twitter, Instagram, TikTok ou Reddit, o bot:

1. publica uma versão "corrigida" usando um domínio alternativo que gera embed melhor no Discord;
2. suprime o embed da mensagem original.

## Configuração (`social_links.json`)

```json
{
  "name": "x",
  "source_domains": ["x.com", "twitter.com"],
  "standard": "x.com",
  "alternatives": ["fxtwitter.com", "fixupx.com"],
  "raw_alternatives": ["d.fxtwitter.com", "d.fixupx.com"]
}
```

| Campo | Uso |
|---|---|
| `source_domains` | hosts reconhecidos (comparação exata, sem `www.`) |
| `alternatives` | domínios usados no link corrigido. O botão 🔁 alterna entre eles |
| `raw_alternatives` | domínios de "mídia direta". O botão 🎬 alterna para eles |
| `standard` | lido, mas não usado |

Redes configuradas:

| Rede | Origem | Alternativas | Raw |
|---|---|---|---|
| x | `x.com`, `twitter.com` | `fxtwitter.com`, `fixupx.com` | `d.fxtwitter.com`, `d.fixupx.com` |
| instagram | `instagram.com` | `oginstagram.com` | `d.oginstagram.com` |
| tiktok | `tiktok.com`, `vt.tiktok.com` | `tnktok.com` | `d.tnktok.com` |
| reddit | `reddit.com` | `vxreddit.com` | `vxreddit.com` |

Validação na carga: toda entrada precisa ter `source_domains` e `alternatives`. Um JSON inválido ou ausente gera `RuntimeError`/`ValueError` na importação, e o Cog não carrega.

## Fluxo (`on_message`)

```mermaid
flowchart TD
    A[Mensagem de usuário não-bot] --> B[find_social_links: regex https?://... + host reconhecido]
    B -- nenhum --> Z[fim]
    B --> C[sanitize_url em cada link]
    C --> D[inicia monitor para suprimir embed do original]
    D --> E[para cada link: envia '[quack!](url-alternativa)' + SocialLinkView]
    E --> F[guarda bindings original → corrigidos]
    F --> G{original ainda existe?}
    G -- não --> H[apaga os corrigidos]
    G -- sim --> Z
```

### Detecção (`find_social_links`)

- Regex `https?://[^\s<>()]+`, sem diferenciar maiúsculas. Links entre `<…>` também são detectados.
- Remove pontuação no final (`.,!?;:'"]}`).
- O host, em minúsculas, sem `www.` e sem ponto final, precisa estar em algum `source_domains`.
- **Todos** os links da mensagem são processados, e cada um gera uma mensagem corrigida.

### Sanitização (`sanitize_url`)

- Aceita só `http` e `https`.
- Remove parâmetros de rastreamento: todos os `utm_*` e mais `a, cxt, fbclid, feature, igsh, igshid, is_from_webapp, mx, q, ref, ref_src, rpxt, s, sender_device, si, share, t, twclid, url`.
- Remove o fragmento (`#…`). Caminho vazio vira `/`.

### Link corrigido (`build_social_url`)

Troca o `netloc` pelo domínio alternativo (índice atual, circular) e publica como markdown: `[quack!](https://fxtwitter.com/...)`.

## Botões (`SocialLinkView`)

Só o **autor da mensagem original** pode usar os botões. Os outros recebem um aviso efêmero.

| Botão | Ação |
|---|---|
| 🔁 | próximo domínio de `alternatives` (desativa o modo raw) |
| 🎬 | liga/desliga o modo raw (`raw_alternatives`). Fica desabilitado se a rede não tiver raw |
| 🗑️ | apaga a mensagem corrigida e o vínculo |

Timeout: `SOCIAL_LINK_VIEW_TIMEOUT_SECONDS` (padrão 300 s). Ao expirar, os botões são removidos da mensagem.

## Supressão do embed original

`_monitor_original_embed` tenta `message.edit(suppress=True)` **a cada 5 s, por até 300 s**, até dar certo.

- Exige a permissão **Gerenciar Mensagens**. Sem ela, só registra aviso no log a cada tentativa.
- Mensagem apagada (`NotFound`) ou DM → considerado sucesso.
- O monitor é cancelado se o original for apagado. Se já existir um monitor para a mesma mensagem, ele é substituído.

A mensagem original **não** é apagada. Só o preview some.

## Vínculos (bindings) em memória

`self.bindings: {original_message_id: [LinkBinding, ...]}`. Cada vínculo guarda o original, o corrigido, o canal, o autor, a data e a view.

- **Original apagado** (`on_message_delete`, `on_raw_message_delete`, `on_bulk_message_delete`, `on_raw_bulk_message_delete`) → todas as mensagens corrigidas dele são apagadas.
- **Corrida na criação:** depois de enviar os corrigidos, o bot busca o original de novo. Se ele já foi apagado, apaga os corrigidos na hora.
- **Limpeza:** a cada `SOCIAL_LINK_CLEANUP_INTERVAL_SECONDS` (padrão 1 h), remove os vínculos com mais de `SOCIAL_LINK_BINDING_TTL_SECONDS` (padrão 24 h). Depois disso, apagar o original não apaga mais o corrigido.
- Tudo se perde num reinício do bot.

## Pontos de atenção

- O host precisa bater **exatamente**: `mobile.twitter.com`, `m.instagram.com`, `vm.tiktok.com` e `old.reddit.com` não são reconhecidos.
- A troca de `netloc` descarta porta e credenciais da URL (irrelevante na prática).
- Remover os parâmetros `q`, `s`, `t` e `url` pode quebrar links que dependem deles, como o tempo de início em `t` ou buscas em `q`.
- O raw do Reddit é igual à alternativa normal (`vxreddit.com`), então o 🎬 não muda nada.
- A variável `logger` usa `logging`, mas o projeto não configura logging. Os avisos podem não aparecer no console.
