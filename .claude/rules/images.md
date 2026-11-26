---
paths:
    - 'commands/images.py'
    - 'src/images/image_utils.py'
    - 'src/images/image_generator.py'
    - 'src/data/idols.py'
    - 'src/data/templates.json'
    - 'static/template/idols/**'
---

# Imagens — Templates de Idols

**Arquivo:** `commands/images.py` — Cog `Images`
**Lógica:** `src/images/image_utils.py`, `src/images/image_generator.py`
**Dados:** `src/data/idols.py` (lista de escolhas), `src/data/templates.json`, `static/template/idols/*.png`
**Banco:** nenhum

Coloca uma imagem (avatar ou anexo) "na mão" de um idol: a imagem é distorcida em perspectiva para encaixar numa área do template.

## `/idols idol [usuario] [imagem]`

| Parâmetro | Tipo | Regra |
|---|---|---|
| `idol` | escolha | valores de `idolList` (`src/data/idols.py`) |
| `usuario` | Member opcional | usa o avatar |
| `imagem` | Attachment opcional | imagem enviada |

**Resposta:** pública, com um arquivo `image.png`.

### Escolha da imagem (`image_utils.get_image`)

A ordem de prioridade é:

1. **Nenhum parâmetro** → procura nas **últimas 15 mensagens** do canal o primeiro anexo com `content_type` `image/*`.
2. **`usuario` informado** e com avatar personalizado → `member.avatar`. Se ele também mandou `imagem`, o avatar tem prioridade.
3. **`imagem` informada** com extensão aceita → o anexo. Extensões aceitas: `.png .jpg .jpeg .bmp .tiff .webp .jfif .gif`.

Sem imagem válida → "Forneça uma imagem válida!".

### Template

`templates.json` → `templates["idols"][idol]`:

```json
"Chuu": {
  "filename": "idols/chuu.png",
  "coords": [[66,164], [261,168], [64,307], [260,304]]
}
```

- `filename` é relativo a `static/template/`.
- `coords` são os 4 cantos de destino, na ordem **superior-esquerdo, superior-direito, inferior-esquerdo, inferior-direito**.
- Template ausente → "Template do idol não encontrado."

Idols disponíveis: Bang Chan (Stray Kids), Karina (Aespa), Chuu, Chaeryeong (Itzy), Momo (Twice), Nayeon (Twice), Chaeyeon (TripleS), Shuhua ((G)I-dle), Gowon (Loossemble), JYP.

### Geração (`image_generator.make_image`)

1. Baixa a imagem pela URL (`requests.get`) e a decodifica com OpenCV. Em GIFs, só o primeiro quadro é usado.
2. Calcula a matriz de perspectiva (`cv2.getPerspectiveTransform`), dos cantos da imagem original para `coords`.
3. `cv2.warpPerspective` sobre uma tela do tamanho do template.
4. Cola o PNG do template **por cima**, usando o canal alfa como máscara. A área "transparente" do template é onde a imagem aparece.
5. Salva em PNG num `BytesIO` e envia.

## Como adicionar um idol

1. Coloque o PNG com a área transparente em `static/template/idols/`.
2. Adicione a entrada em `src/data/templates.json`, com `filename` e as 4 `coords`.
3. Adicione o **mesmo nome** em `idolList` (`src/data/idols.py`). O nome é a chave que liga a escolha ao template.

## Pontos de atenção

- Membro sem avatar personalizado (`member.avatar is None`) → "Forneça uma imagem válida!". O avatar padrão não é usado.
- O download e o processamento são síncronos e bloqueiam o event loop. Imagens grandes deixam o bot lento.
- Uma URL que não é imagem (ou um download que falhou) faz `cv2.imdecode` devolver `None`, e a geração quebra.
- O template precisa ter canal alfa: `paste(..., mask=background_image)` falha com PNG sem transparência.
