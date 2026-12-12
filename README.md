# Linux Corporation

Static storefront for AI tools and digital subscriptions.

The catalog, product pages, cart, favorites, and WhatsApp ordering all run from this folder.

## How this repo is built

The pages started as a downloaded snapshot of a Next.js site (source noted in `README.txt`). `build_static.py` turns that snapshot into plain static files: it strips the Next.js runtime scripts and flight data, rewrites asset URLs to local paths, and pulls page titles and category badges out of the HTML.

## Serve it locally

```bash
py serve.py --port 5500
```

Then visit http://127.0.0.1:5500/

## Layout

- `index.html`, `categories.html`, `tools.html`, `about.html`, `contact.html`, `privacy.html`, `refund.html`, `terms.html`, `login.html`, `favorites.html` — the pages
- `catalog.json` — the product catalog
- `categories/`, `tools/` — category and tool pages
- `build_static.py` — snapshot → static site converter
- `serve.py` — local static server
- `site.css`, `site.js` — shared styles and scripts
- `uploads/` — uploaded assets
- `_next/` — leftover snapshot assets that are still live: 1 CSS file + 6 woff2 fonts referenced by the pages, plus the optimizer logo image `serve.py` uses as its `/logo.png` fallback. The other 49 unreferenced build outputs were pruned on 2026-11-29; do not delete or blanket-ignore `_next/` — the site serves these 8 files.
