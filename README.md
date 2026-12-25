# ANARINA FASHION - Brand System 2026

Identidade visual profissional construída a partir do manual 2026.

## Direção escolhida

- Logo principal: Conceito 01, Água, Sol e Fogo
- Versão reduzida: Conceito 06, Monoline Água e Luz
- Submarca: Conceito 04, Premium Minimalista

## Como abrir

Abra `index.html` no browser, ou sirva a pasta:

```bash
python -m http.server 4173
```

Depois visite:

- Brand board: http://localhost:4173/index.html
- Landing page: http://localhost:4173/landing.html
- Instagram: http://localhost:4173/instagram.html
- Assets para desenvolvimento: http://localhost:4173/dev-assets/index.html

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
