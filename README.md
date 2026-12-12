# Filament Clip Studio — browser edition

Generate readable filament clips for Bambu Lab, MarsWork, Cookiecad, Amolen, Sunlu, Jayo, Polymaker, Panchroma, Inland, Insignia, Hobby Lobby, Protopasta (cardboard and plastic spools), Geeetech, Creality and Shimmerfil spools (each clip is fitted and tested for its brand's spool; Polymaker, Panchroma, Inland, Insignia and Protopasta cardboard spools have their own clips too). Live at https://filamentclip.com: the front page is `index.html`, the generator is `studio.html`, plus `guide.html` and `accessories.html`. Spool requests use the GitHub issue form in `.github/ISSUE_TEMPLATE/spool-request.yml`. This free static application runs its calculations on your device, with no account, paid generation service, or uploaded batches.

## Use

Choose filament combinations, import a CSV if desired, review labels and any shortened names, then download a ZIP containing one multi-plate 3MF and an import-ready CSV. Pick your printer by brand and bed size (Bambu Lab, Creality, Elegoo, Anycubic, Snapmaker, Prusa) and the slicer to open the project in (Bambu Studio, Orca Slicer, Creality Print, ElegooSlicer, Anycubic Slicer Next, Snapmaker Orca, PrusaSlicer); the 3MF is written the way that slicer reads it. Assign the real printing filament presets and inspect the slice before printing.

The official catalog is maintained through this repository by its owner. Visitors can select catalog entries; there is no public catalog-writing endpoint. Forks may maintain their own catalogs under the license. Drafts and named batches are stored in browser local storage and do not synchronize between devices. Download CSV backups before clearing browser data.

The first visit downloads about 28 MB of application/runtime assets. A desktop browser is recommended for large batches. Quantity is limited to 100 clips. Three fonts, independent text parts, inlay/engraved styles, printer keep-outs and actual-filament plate grouping are supported. Every clip prints flat, front face down, with or without a holder sleeve, and the plate layout uses that flat footprint. In a Bambu Studio project each text line is an editable text part. Choose **Holder sleeve → Include holder sleeve** to use the author-supplied collar models for AMS holders; the correct version is selected automatically for each spool. Spreadsheet CSV files are uploaded with Import CSV, or rows copied from a spreadsheet are added with Paste rows.

## Local use and hosting

Serve this directory as static files (for example `python3 -m http.server 8000`) and open http://localhost:8000. Do not open index.html with file://. All runtime dependencies are included; no generation server is needed. The site is published by the workflow described below. There are no credentials, analytics, paid API calls, or private batch files in this distribution.

## Mechanical lineage

The accepted revision-10 `author/Accepted_Geometry.scad` is unchanged. Since 2026-12-02 every vendor's clip body is generated from the owner's parametric OpenSCAD template, `tools/clip_template/clip_template.scad`, with one preset per vendor in `clip_template.json` (open it in OpenSCAD's Customizer, or `openscad -p clip_template.json -P "Bambu Lab" -D with_sleeve=true -o out.stl clip_template.scad`). Every clip shares one design: a uniform 3 mm faceplate with 3 mm corners, a groove that rides both flanges on the 200 mm flange circle, legs only as tall as their fastener needs (latch, button, spike or bead channel; outer legs for spools with an outside ledge) with 3 mm rounded corners, a 5 mm tunnel with a 2.2 mm bore and rounded ends, and the holder sleeve. `tools/prepare_bodies.py` turns the template's STLs into `author/<stem>.stl`, and `author/print_geometry.py` holds each body's measured footprint. The owner print-tested the generated set on each vendor's spools. These clips are filament retainers, not spool carrying handles.

MGM86's excellent filament clips inspired the design and served as visual/dimensional references. See [MGM86](https://makerworld.com/en/@mgm86) and [Filament Clip with Label and Stock Indicator](https://makerworld.com/en/models/2163144-filament-clip-with-label-and-stock-indicator). No MGM mesh is bundled here. This attribution describes provenance; it is not an independent legal determination of originality.

The browser's OpenSCAD build encountered a hull error when directly compiling the Bambu body. Accordingly, author-generated binary body masters are compiled from the unchanged source using desktop OpenSCAD; the browser imports those masters and applies the variable lettering. Changes to official spool fits require rebuilding the masters, preserving their source hashes, and physical testing.

## Shop links

Every catalog entry has `shop_url`, the exact spool on the manufacturer's store (Best Buy for Insignia, Hobby Lobby, Micro Center for Inland). The studio shows it under Color / name and opens it in a new tab. Where a store sells a spool and a refill, it links the spool. `null` means the store no longer lists the product. `tools/refresh_catalog.py` keeps the links current.

## Validation and limits

On 2026-09-13, local browser tests generated both clip types, a 100-clip/4-plate shared-color project, and an 11-clip actual-filament project with separate plates. CSV invalid-record reporting and truncation acknowledgment passed. Bambu Studio 02.08.02.61 imported the two-clip project with both assemblies reported manifold. Headless slicing aborted in this environment, so successful slicing and physical printing of the browser exports remain unverified. Read `VALIDATION.md` before relying on the release.

## License

Application code and original project contributions: GPL-3.0-or-later, authorized by Avishai Avivi on 2026-09-13. See LICENSE. Third-party components retain their own licenses; see THIRD_PARTY.md. Manufacturer names identify compatibility and filament products; no endorsement is implied.

## Build, tests and deployment

GitHub Actions (`.github/workflows/pages.yml`) runs the fast checks on every push and pull request, then deploys `main` to Cloudflare Workers static assets (https://filamentclip.com, configured in `wrangler.jsonc`; headers in `_headers`). It needs the repository variable `CLOUDFLARE_ACCOUNT_ID` and secret `CLOUDFLARE_API_TOKEN` (Workers Scripts: Edit). When the variable `PRIMARY_HOST` is set, GitHub Pages serves only a redirect to it (old links keep working, and `downloads/catalog.csv` stays available there). The Pages source must be set to **GitHub Actions** (Settings → Pages).

- `python tests/test_quick.py` — catalog integrity, CSV import regressions and the catalog feed (no OpenSCAD needed).
- `node tests/test_paste.mjs` — conversion of rows pasted from a spreadsheet.
- `python tests/test_refresh.py` — the catalog refresh tool against canned store pages (new colors added, nothing removed, unsafe or swatch-less colors reported instead, US-only Sunlu rows, shop links, Chrome-crawl data).
- `tools/BROWSER_REFRESH.md` — how an agent with Claude in Chrome reads Cookiecad, Creality, Micro Center, Best Buy and Hobby Lobby for `tools/refresh_catalog.py --browser-data`.
- `node tests/test_feedback.mjs` — the anonymous feedback endpoint (validation, normalization, moderation, XSS and injection payloads, rate limits) and a check that `feedback.js` never writes visitor text as markup.
- `python tools/build_site.py` — writes `downloads/catalog.csv` (the Google Sheets builder imports it with `=IMPORTDATA`) and `SOURCE_HASHES.json`. The deploy also stamps the build badge with the commit and date. Both files are generated, not committed.
- `python tests/test_flat_exports.py` exports every vendor's clip (with and without sleeve) through the studio's own WebAssembly OpenSCAD run by Node (no OpenSCAD install needed) and checks the 3MF; run it by hand after geometry changes (a minute or two).
- `python tools/prepare_bodies.py "<folder of vendor STLs>"` rebuilds `author/<vendor>.stl` and `<vendor>_sleeve.stl` from the owner's STLs (merges shells, strips baked-in text, centres them) and records hashes in `author/Bodies_Provenance.json`.

## Feedback

After a ZIP download the studio offers an optional, anonymous rating (`feedback.js`, `feedback.css`, shown by `#feedbackPrompt` in `studio.html`), and `feedback.html` hosts the same form. Responses go to `POST /api/feedback` (`worker/feedback.js`, routed from `worker/stat.js`) and are stored in the D1 table `feedback` (`worker/0003_create_feedback.sql`): timestamp, source, 1-5 rating, allowlisted topic ids and a plain-text comment of up to 500 characters. Nothing identifies the visitor. The Feedback page lists the latest 100 responses and a rating summary from `GET /api/feedback` (cached for a minute, no CORS headers), showing only date, stars, topics and comment, set with `textContent` in `feedback_list.js` and never as markup. The server normalizes comments again on the way out, so even a row edited by hand in the console cannot carry markup. Comments are normalized on the server (Unicode NFKC, whitespace collapsed, control and invisible characters and angle brackets removed, a leading `=`, `+`, `-` or `@` defused for spreadsheet exports) and every query is parameterized.

The migrations (`0003` creates the table, `0004` adds the `hidden` switch, `0005` adds the `flag` column used for held comments, `0006` adds `reply` and `reply_ts` for public replies) are not applied by the deploy. Apply them once to the same D1 database as the others (`npx wrangler d1 migrations apply clip-studio-usage --remote`, or paste the file into the D1 console). Held comments: the Worker checks each comment for links and contact details, a short list of abusive words (`PROFANITY` in `worker/feedback.js`; whole words only, and look-alike spellings like `sh1t` or `f u c k` are caught), spam phrases and runs of one character, all-caps text, and the same comment sent twice in a day. A flagged comment (`flag` = `link`, `language`, `spam`, `caps` or `duplicate`) is still stored, but its text is withheld from the page; its rating and topics still show. `spam` rows are hidden entirely (`hidden` = 1). The visitor always sees the same "thanks", so nobody learns what tripped the filter. Review what is being held and decide:

```
SELECT id, flag, comment FROM feedback WHERE flag IS NOT NULL AND hidden = 0
UPDATE feedback SET flag = NULL WHERE id = 42     -- approve: the comment is published
UPDATE feedback SET hidden = 1 WHERE id = 42      -- remove the whole response
```

The filter is deliberately short and simple, and no word list is complete; the real safety nets are that everything is shown as inert text and that nothing is published until you clear it.

Replying: a reply shows under the comment on the Feedback page as "Reply from Clip Studio" with its date. It is plain text of up to 600 characters, cleaned the same way as visitor text, and withheld along with a flagged comment:

```
UPDATE feedback SET reply = 'Thanks! ...', reply_ts = unixepoch() WHERE id = 42
UPDATE feedback SET reply = NULL, reply_ts = NULL WHERE id = 42   -- take a reply down
```

Spam volume: add a Cloudflare rate limiting rule in the dashboard (Security, WAF, Rate limiting rules) for requests where the URI path equals `/api/feedback` and the method is `POST`, counted per IP address (the limits you can choose depend on your plan). Cloudflare enforces it at the edge, so the site still never stores an IP. Cloudflare Turnstile is the next step if spam gets through.

To hide an abusive or personal response from the page (it stays in the table), set its flag, then it disappears from the list and the counts within a minute:

```
npx wrangler d1 execute clip-studio-usage --remote --command "UPDATE feedback SET hidden = 1 WHERE id = 42"
```

To read responses, including their ids, use the D1 console or:

```
npx wrangler d1 execute clip-studio-usage --remote --command "SELECT id, datetime(ts,'unixepoch') AS at, source, rating, tags, comment, flag, hidden FROM feedback ORDER BY id DESC LIMIT 50"
```

## Change log

`changelog.json` feeds the public change log at https://filamentclip.com/changelog. For every change a visitor would notice, add an entry at the top (newest first) with the UTC date, a kind (`New`, `Improved`, `Fixed` or `Removed`), a short title and one or more plain-language details. `tests/test_quick.py` checks the format and order.

The Google Sheets CSV builder: https://docs.google.com/spreadsheets/d/17I2c2LSQdosgysyYz1NXYAqdRnsjegUHCgwkq1jBLrE/copy

## Catalog refresh

`python tools/refresh_catalog.py` compares `author/Catalog.json` with the manufacturers' own stores and prints a report; add `--apply` to write what it can add safely (and `--report FILE` to keep the report). It only adds, never removes or renames, because saved batches refer to ids. Bambu Lab (store pages and swatch images), Amolen, Geeetech, MarsWork, Polymaker and Panchroma (Shopify product feeds) get new colors on products already listed, and new Bambu filament lines. Sunlu, Jayo and Protopasta, new product lines at the other vendors, and any new color with no known swatch are listed under "Needs a human look" for you to add by hand. Cookiecad, Creality, Best Buy (Insignia) and Hobby Lobby publish no feed and Micro Center (Inland) blocks automated requests, so those stay manual. `author/Refresh_State.json` remembers which products were already seen so the report only mentions what is new. A daily scheduled task runs the tool and opens a pull request when something changed; it never merges.
