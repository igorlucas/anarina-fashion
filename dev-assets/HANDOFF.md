# Handoff para desenvolvimento

Este pacote existe para o developer pegar logos, ícones, figuras e tokens sem recortar o PDF.

## Regra principal

- Logos: usar os PNG de alta resolução em `logos/png`. São os logos do manual, com fundo transparente.
- Em fundo escuro, usar as versões `*-on-dark.png`.
- Ícones, figuras e componentes de UI: usar **SVG**.
- Tema da landing: azul-marinho Midnight Blue `#0D1A26`, com `#14293D` nos cartões e `#0F2030` no hero. Topo em Ivory Silk com o logo do Conceito 06 nas cores originais (`logo-reduced-on-light.png`) e uma onda com fio dourado a separar do azul.
- Fotografia: o hero da landing usa `photography/hero-dancer-navy.jpg` (versão azul de `hero-dancer-green.jpg`, feita por `scripts/navy-hero.py`), imagem gerada por IA a partir do hero do manual e do avatar `photography/hero-avatar.png`. As mãos (cinco dedos, unhas longas nude) e o brinco de pedra dourada foram corrigidos por `scripts/fix-hero-details.py`, a partir de `hero-dancer-green-v1.jpg` e dos recortes em `photography/hero-fixes`. As coleções usam as fotos de estúdio em `photography/collections`, com o fundo levado a branco puro (`scripts/unify-white-backgrounds.py`) para se fundir com os cartões `#ffffff`. Na landing, cada modelo aparece num cartão claro com carrossel. As fotos de mármore oriental-01 e oriental-02 ficam fora da página.

## O que o PDF realmente contém

| Asset | Resolução nativa | Exportação para desenvolvimento |
| --- | --- | --- |
| Logo principal, Conceito 01 | 507 x 529 | cerca de 2135 x 2226 |
| Logo reduzida, Conceito 06 | 563 x 568 | cerca de 2084 x 2103 |
| Submarca, Conceito 04 | 546 x 482 | cerca de 2295 x 2004 |
| Sol / água / roseta | 738 / 972 x 341 / 356 | só referência; no código usar o SVG |
| Fotos das coleções | conforme o ficheiro enviado | landing e catálogo |
| Mockup da landing | 2317 x 1738 | referência de layout |

O manual guarda cada logo como imagem raster com máscara. A extração aplica essa máscara e renderiza a página do PDF em alta resolução, para o ficheiro ficar igual ao que se vê no manual. A imagem nativa continua em `logos/png/native`.

## Como usar no código

```html
<img src="/dev-assets/logos/png/logo-primary.png" alt="ANARINA FASHION" />
<img src="/dev-assets/logos/png/logo-reduced-on-light.png" alt="" />
<img src="/dev-assets/logos/png/logo-submark-on-dark.png" alt="" />
<link rel="icon" href="/dev-assets/logos/favicon/favicon-32.png" />
<link rel="apple-touch-icon" href="/dev-assets/logos/favicon/favicon-180.png" />
```

## Tamanhos exportados

- Logos de alta resolução, fundo transparente
- Logos nativos do PDF, com a máscara aplicada
- Favicon 16, 32, 48, 180, 192, 512 e `favicon.ico`
- Ícones SVG + PNG 24, 32, 48, 64, 128
- Figuras SVG + PNG 256, 512, 1024

## Pastas

- `logos/png` - logos do manual, fundo transparente
- `logos/png/native` - extração nativa do PDF
- `logos/favicon` - ícones de browser e app
- `icons/svg` e `icons/png` - estilos de dança, WhatsApp claro e escuro, manequim, seta, brilho
- `figures/svg` e `figures/png` - sol, água, chama, roseta, divisor
- `photography/collections/orientais` - fotos da coleção oriental, fundo original de estúdio
- `photography/collections/latina` - fotos da coleção latina; latina-03 com fundo branco de estúdio
- `photography/collections-original` - cópia das fotos originais
- `photography/reference` - recorte do hero, só como referência
- `tokens/tokens.json` - cores, fontes e logos oficiais

## Como voltar a exportar

```bash
python scripts/extract-pdf-logos.py
python scripts/theme-collection-backgrounds.py
python scripts/fill-collection-cards.py
python scripts/export-dev-assets.py
```

## Produção

Para impressão, bordado, corte ou hero em ecrã grande, pedir ao designer os ficheiros originais em SVG/AI/PDF vetorial e as fotos autorais. O manual sozinho não chega para isso.
