# Browser crawl for the vendors a script cannot read

Five vendors have no usable product feed, or block scripts: **Cookiecad, Creality, Inland (Micro Center), Insignia (Best Buy), Hobby Lobby**.
The owner has approved reading their public product pages with **Claude in Chrome** (the owner's own browser) for the catalog refresh.
That is the only approved route: do not use `curl`, `wget`, a script, a cache or a mirror for these sites, and do not try to get around a
bot check, CAPTCHA or login. If a page will not load in Chrome, skip it and say so.

Claude in Chrome only exists in a session linked to the owner's computer (the Claude desktop app with Chrome running). A scheduled cloud run
has no Chrome; it then skips this crawl and the report says which vendors were not read.

## Two ways to drive Chrome

1. **Claude in Chrome** (preferred): the extension's own tools, in a session linked to the owner's computer.
2. **A shell on the owner's Mac** (for example Desktop Commander): `tools/chrome_read_macos.sh URL OUT [WAIT] [JS]` opens the page in the
   owner's real Chrome, evaluates a JavaScript expression and saves the result. Chrome needs *View > Developer > Allow JavaScript from
   Apple Events* once. Run listing pages first (a listing yields many products per load), then only the pages that need a closer look, with
   a pause of several seconds between pages. Remote shells return after a few seconds, so start the crawl with `nohup ... &` and read the
   output files afterwards.

What the first crawl (2026-11-29) found, so the next one knows what to expect:

- **Micro Center (Inland)**: the search listing (`/search/search_results.aspx?Ntt=inland+1.75mm+filament+cardboard+spool&page=N`, 24 per page,
  pages 1 to 9) shows titles with the color and SKU; the catalog's 175 SKUs match 162 of them. The rest are plastic-spool rolls, 0.5 kg Fiberon
  filaments, multi-packs and rolls whose title only says "Spool", which the catalog excludes on purpose.
- **Cookiecad**: `https://cookiecad.com/shop` lists every product on one page (paging changes nothing). The store renames pages: old
  `copy-of-...` addresses redirect to whatever product holds the name now, so match by type and color, not by address. A crawl that finds the
  same type and color at a new address updates `shop_url` (the `source` address is kept as provenance).
- **Best Buy / Hobby Lobby / Creality**: search and collection pages load lazily or come back empty; read the product pages the catalog
  already lists instead.

## What to collect

Open each vendor's filament pages in a **new tab**, read them (page text or the page's own JSON-LD / variant selector), and write one file per
vendor, `<folder>/<Vendor>.json`:

```json
{
  "vendor": "Inland",
  "collected": "2026-11-29",
  "complete": true,
  "items": [
    {"url": "https://www.microcenter.com/product/503741", "filament_type": "PETG", "color": "White", "sku": "503741",
     "title": "Inland 1.75mm PETG ...", "available": true, "form": "spool", "swatch": "#F4F4F2"}
  ]
}
```

- `url` is the page of **that exact color's spool**, https, on the vendor's own host. It becomes the studio's "View this spool" link.
  Where a color only exists in a selector on a shared page, use that page's URL (add `?variant=...` only if the store really uses it).
- `filament_type` and `color` use the store's wording; the tool matches them to existing catalog lines case-insensitively.
- `form` is `spool` or `refill`. If a store sells both, **collect the spool**. Refill-only items are ignored by the tool.
- `swatch` is optional (a `#RRGGBB` read from the store's own swatch). Without it the tool reuses the color of the same name elsewhere in
  the catalog, or reports the color for a human.
- `complete: true` only when every filament page for that vendor was read; the tool then lists catalog entries not seen (it never removes any).

Pages to start from (the catalog's own `source` URLs show every line already covered):

| Vendor | Start at |
|---|---|
| Cookiecad | https://cookiecad.com/collections (filament collections; one page per color) |
| Creality | https://store.creality.com/collections/filament (1 kg single spools only; no multi-packs, no refills) |
| Inland | Micro Center filament listing: 1.75 mm, 1 kg, title says "Cardboard Spool" (see the catalog `note` for the exact filters) |
| Insignia | Best Buy Insignia 3D printer filament pages; read the color selector |
| Hobby Lobby | Hobby Lobby 3D printing filament pages (1.75 mm, 330 m / 2.2 lb); read the color selector |

## Then

```
python3 tools/refresh_catalog.py --browser-data <folder> --report /tmp/refresh-report.md          # check
python3 tools/refresh_catalog.py --browser-data <folder> --apply                                  # add what is safe
```

The tool adds new colors on lines the catalog already has (the page is the link), reports new filament lines and colors without a swatch
for a human, and ignores items whose URL is not on the vendor's own host. Then run the tests listed in the README.
