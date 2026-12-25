# ANARINA FASHION - Brand System 2026

Identidade visual profissional construída a partir do manual 2026.

## Direção escolhida

- Logo principal: Conceito 01, Água, Sol e Fogo
- Versão reduzida: Conceito 06, Monoline Água e Luz
- Submarca: Conceito 04, Premium Minimalista

## Como abrir

Abra `index.html` (a landing page) no browser, ou sirva a pasta:

```bash
python -m http.server 4173
```

Depois visite:

- Landing page: http://localhost:4173/index.html
- Brand board: http://localhost:4173/brand.html
- Instagram: http://localhost:4173/instagram.html
- Assets para desenvolvimento: http://localhost:4173/dev-assets/index.html

## Publicar no Render

O site é publicado como Static Site a partir deste repositório, com a configuração em `render.yaml`:

- Build Command: `python3 scripts/build-site.py`
- Publish Directory: `dist`

O script copia para `dist/` apenas a landing page e os ficheiros que ela usa. Cada `git push` para `main` volta a publicar o site.

## Assets para o developer

O pacote em `dev-assets/` é o que o desenvolvimento deve usar. Não recortar o PDF.

- Logos: PNG de alta resolução, iguais ao manual, com fundo transparente
- Ícones e figuras: SVG, com PNG 24 a 128 e 256 a 1024
- Favicon: 16, 32, 48, 180, 192, 512 e `favicon.ico`
- Tokens: `dev-assets/tokens/tokens.json`

Guia completo: `dev-assets/HANDOFF.md`.

Para voltar a exportar:

```bash
python scripts/extract-pdf-logos.py
python scripts/export-dev-assets.py
```

## Penpot

Siga `penpot/IMPORT.md` para montar o mesmo sistema no Penpot.

## Nota de produção

Os logos foram extraídos do PDF do manual, com a máscara original e fundo transparente. Servem para UI, redes e apresentação. A versão final de produção deve ser vetorizada. As fotos do manual são referência e devem ser substituídas por fotografia autoral.
