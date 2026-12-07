"""Fast checks that need no OpenSCAD. Run on every push by .github/workflows/pages.yml.

  python tests/test_quick.py        (or: python -m pytest tests/test_quick.py)

The geometry test (test_flat_exports.py) runs the studio's own WebAssembly OpenSCAD through Node (no OpenSCAD install
needed) and is run by hand before accepting geometry changes.
"""
import csv, io, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'author'))
sys.path.insert(0, str(ROOT / 'tools'))
import generator as g  # noqa: E402
import build_site  # noqa: E402

REQUIRED = ['manufacturer', 'filament_type', 'color_name', 'quantity']


def test_catalog_integrity():
    products = g.CATALOG
    assert len(products) > 0
    ids = [p['id'] for p in products]
    assert len(ids) == len(set(ids)), 'duplicate product ids'
    triples = [(p['manufacturer'], p['filament_type'], p['color_name']) for p in products]
    assert len(triples) == len(set(triples)), 'duplicate manufacturer/type/color rows'
    for p in products:
        for field in REQUIRED[:3]:
            assert p[field].strip() == p[field] and p[field], (p['id'], field)
        assert re.fullmatch(r'#[0-9A-Fa-f]{6}', p['swatch']), (p['id'], p['swatch'])


def test_json_files_parse_and_assets_exist():
    for path in list((ROOT / 'author').rglob('*.json')) + [ROOT / 'assets.json']:
        json.loads(path.read_text(encoding='utf-8'))
    for name in json.loads((ROOT / 'assets.json').read_text()):
        assert (ROOT / name).is_file(), f'assets.json lists missing file {name}'


def test_csv_import_matches_browser_regression():
    # Same records as qa.html: rows 3 (unknown combination) and 5 (quantity 0) are skipped.
    text = ('manufacturer,filament_type,color_name,quantity\nBambu Lab,PETG-HF,Blue,2\n'
            'Unknown,PLA,Nope,1\nCookiecad,PLA,Dark Magic,3\nBambu Lab,PETG-HF,Blue,0\n')
    result = g.import_csv(text)
    assert result['imported'] == 2 and result['total'] == 5
    assert [r['row'] for r in result['skipped']] == [3, 5]


def _skip_reason(manufacturer, filament_type, color_name):
    out = g.import_csv('manufacturer,filament_type,color_name,quantity\n' + ','.join(f'"{x}"' for x in (manufacturer, filament_type, color_name)) + ',1\n')
    return out['skipped'][0]['reason'] if out['skipped'] else None

def test_rejections_say_what_did_not_match():
    # Typo in the manufacturer: the exact mistake from a visitor's feedback ("Bambu Labs").
    r = _skip_reason('Bambu Labs', 'PLA Basic', 'Black')
    assert 'Manufacturer \u201cBambu Labs\u201d is not in the catalog' in r and 'Did you mean \u201cBambu Lab\u201d' in r and 'Sunlu' in r
    # Typo in the type, and in the color: a confident suggestion, no "very new product" noise.
    r = _skip_reason('Bambu Lab', 'PLA Basik', 'Black'); assert 'Did you mean \u201cPLA Basic\u201d' in r and 'refreshed' not in r
    r = _skip_reason('Bambu Lab', 'PLA Basic', 'Blak'); assert 'no color \u201cBlak\u201d' in r and 'Did you mean \u201cBlack\u201d' in r
    # Nothing close: say so, and say when the catalog was last refreshed so a new product can be told from a typo.
    r = _skip_reason('Bambu Lab', 'Unobtainium', 'Black'); assert 'no filament type' in r and 'last refreshed ' + g.CATALOG_UPDATED in r
    # Right name, wrong manufacturer.
    r = _skip_reason('Bambu Lab', 'CoPE', 'Black'); assert 'listed under Panchroma' in r
    assert _skip_reason('', 'PLA', 'Black').startswith('The manufacturer is blank.')
    # Reasons are plain text that the page escapes; they never contain markup of their own.
    assert not re.search(r'[<>]', _skip_reason('<b>x</b>', '<img src=x>', '<script>'))

def test_import_accepts_spelling_that_differs_only_in_case_and_punctuation():
    for spelling in (('bambu lab', 'pla-basic', 'black'), ('Bambu  Lab', 'PLA   Basic', 'BLACK')):
        assert _skip_reason(*spelling) is None, spelling
    assert _skip_reason('Bambu Lab', 'PLA Basic', 'Black') is None

def test_csv_import_limits_and_headers():
    over = g.import_csv('manufacturer,filament_type,color_name,quantity\nBambu Lab,PETG-HF,Blue,60\nBambu Lab,PETG-HF,Blue,60\n')
    assert over['total'] == 60 and len(over['skipped']) == 1
    # Extra columns (e.g. a Status column) and a byte-order mark are accepted.
    extra = g.import_csv('﻿manufacturer,filament_type,color_name,quantity,Status\nCookiecad,PLA,Dark Magic,1,OK\n')
    assert extra['imported'] == 1
    try:
        g.import_csv('maker,type,color,qty\nx,y,z,1\n')
    except ValueError:
        pass
    else:
        raise AssertionError('wrong headers must be rejected')


def test_every_entry_links_to_its_own_store():
    from urllib.parse import urlparse
    for p in g.CATALOG:
        assert 'shop_url' in p, p['id']
        u = p['shop_url']
        if u is None:
            continue   # the store no longer lists it; the studio says so instead of linking
        x = urlparse(u)
        assert x.scheme == 'https' and x.netloc == urlparse(p['source']).netloc and not re.search(r'[\s"\'<>]', u), (p['id'], u)


def test_studio_shows_a_safe_shop_link_under_color():
    studio = (ROOT / 'studio.html').read_text(encoding='utf-8')
    assert 'function shopLink(' in studio and 'rel="noopener noreferrer"' in studio and 'target="_blank"' in studio
    assert "protocol!=='https:'" in studio
    assert studio.index('${shopLink(p)}') > studio.index('data-field="product"') and studio.index('${shopLink(p)}') < studio.index('<label>Quantity')


def test_catalog_csv_feed_matches_catalog():
    rows = list(csv.reader(io.StringIO(build_site.catalog_csv_text())))
    assert rows[0] == build_site.CATALOG_HEADER
    assert [tuple(r[:3]) for r in rows[1:]] == [(p['manufacturer'], p['filament_type'], p['color_name']) for p in g.CATALOG]
    # Every feed row must round-trip through the studio's own CSV import.
    text = 'manufacturer,filament_type,color_name,quantity\n' + ''.join(
        ','.join('"%s"' % v.replace('"', '""') for v in r[:3]) + ',1\n' for r in rows[1:])
    unmatched = [s for s in g.import_csv(text, capacity=10**6)['skipped'] if 'combination' in s['reason']]
    assert not unmatched, unmatched[:3]


def test_source_hashes_cover_tracked_files():
    hashes = build_site.source_hashes()
    assert 'index.html' in hashes and 'author/Catalog.json' in hashes
    assert not any(k.startswith('.github/') or k in build_site.GENERATED for k in hashes)


def test_accessories_manifest_matches_stl_files():
    import struct
    acc = json.loads((ROOT / 'downloads' / 'accessories' / 'accessories.json').read_text(encoding='utf-8'))
    ids = [i['id'] for i in acc['items']]
    assert len(ids) == len(set(ids)), 'duplicate accessory ids'
    for item in acc['items']:
        assert item['kind'] in ('holder', 'template'), item['id']
        assert item.get('pairs', '').strip(), item['id'] + ' needs pairing text for its card'
        page = (ROOT / 'accessories.html').read_text(encoding='utf-8')
        assert f'id="{item.get("mount")}"' in page, item['id'] + ' needs a mount anchor that exists on accessories.html'
        data = (ROOT / 'downloads' / 'accessories' / item['file']).read_bytes()
        count = struct.unpack('<I', data[80:84])[0]
        assert len(data) == 84 + 50 * count, f"{item['file']} is not a valid binary STL"
        lo, hi = [float('inf')] * 3, [float('-inf')] * 3
        for t in range(count):
            v = struct.unpack('<9f', data[84 + 50 * t + 12:84 + 50 * t + 48])
            for k in range(9):
                lo[k % 3] = min(lo[k % 3], v[k]); hi[k % 3] = max(hi[k % 3], v[k])
        size = [round(hi[k] - lo[k], 2) for k in range(3)]
        assert all(abs(a - b) < 0.05 for a, b in zip(size, item['size'])), (item['file'], size, item['size'])

def test_accessories_plan_and_3mf():
    import tempfile, zipfile, xml.etree.ElementTree as ET
    import accessories
    from batch_export import write_batch
    devices = accessories.validate_devices({'ams_ht': '2', 'ams_2_pro': 1, 'spacepi_x4': 1})
    names = {a['name']: a['quantity'] for a in accessories.summary(devices)}
    assert names == {'AMS HT mounting template': 1, 'One-post holder': 2, 'AMS 2 Pro mounting template': 1,
                     'Four-post holder': 1, 'Creality SpacePi X4 mounting template': 1, 'Two-post holder': 2}
    for printer in ('bambu-350x320', 'bambu-340x320', 'bambu-330x320'):
        variants, plates = accessories.plan(devices, g.PRINTERS[printer], 3)
        assert sum(len(p['items']) for p in plates) == 8, printer
        for p in plates:
            x0, y0, x1, y1 = p['area']
            for i in p['items']:
                assert x0 - 1e-6 <= i['x'] and i['x'] + i['w'] <= x1 + 1e-6 and y0 - 1e-6 <= i['y'] and i['y'] + i['h'] <= y1 + 1e-6
    for printer in ('bambu-256x256', 'bambu-180x180'):
        variants_s, plates_s = accessories.plan({'ams_2_pro': 1}, g.PRINTERS[printer], 0)
        names_s = [v['check']['lines'][0] for v in variants_s]
        assert 'Four-post holder' not in names_s and sum('Split four-post holder' in n for n in names_s) == 2, (printer, names_s)
        assert accessories.summary({'ams_2_pro': 1}, g.PRINTERS[printer])[1]['name'] == 'Split four-post holder'
        for p in plates_s:
            x0, y0, x1, y1 = p['area']
            for i in p['items']:
                assert x0 - 1e-6 <= i['x'] and i['x'] + i['w'] <= x1 + 1e-6 and y0 - 1e-6 <= i['y'] and i['y'] + i['h'] <= y1 + 1e-6
    assert [v['check']['lines'][0] for v in accessories.plan({'ams_2_pro': 1}, g.PRINTERS['bambu-350x320'], 0)[0]][1] == 'Four-post holder'
    pieces = accessories.load_pieces('Split_4_post_holder.stl')
    assert len(pieces) == 2 and all(abs(w - 163.3) < 0.5 and abs(h - 58.01) < 0.05 for _, _, w, h in pieces)
    assert accessories.plan({'ams_ht': 1}, g.PRINTERS['bambu-180x180'], 0)[1]
    for bad in ({'ams_ht': 21}, {'ams_ht': -1}, {'toaster': 1}, {'ams_ht': True}):
        try:
            accessories.validate_devices(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    s = g.validate(dict(rows=[dict(product=g.CATALOG[0]['id'], quantity=1)], settings=dict(printer='bambu-350x320', devices=devices)))['settings']
    variants, plates = accessories.plan(s['devices'], g.PRINTERS['bambu-350x320'], 0)
    for n, p in enumerate(plates):
        p['number'] = n + 1; p['origin'] = [n * 420, 0]
    out = Path(tempfile.mkdtemp()) / 'accessories.3mf'
    write_batch(out, variants, plates, s, g.PRINTERS['bambu-350x320'], g.AUTHOR)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        model = ET.fromstring(z.read('3D/3dmodel.model'))
    assert len(model.findall('.//m:build/m:item', {'m': g.NS})) == 8

def test_github_pages_redirect_stub():
    import tempfile
    out = Path(tempfile.mkdtemp())
    build_site.write_redirect_stub(out, 'https://filamentclip.com/')
    for name in ('index.html', '404.html'):
        page = (out / name).read_text()
        assert "location.replace('https://filamentclip.com' + p" in page and 'url=https://filamentclip.com/' in page
    assert (out / 'downloads' / 'catalog.csv').read_text() == build_site.catalog_csv_text()

def test_support_footer_on_public_pages():
    for name in ('index.html', 'studio.html', 'guide.html', 'accessories.html', 'changelog.html', 'feedback.html'):
        html = (ROOT / name).read_text(encoding='utf-8')
        assert html.count('class="support"') == 1, name
        assert 'href="https://ko-fi.com/clipstudio"' in html, name
        assert 'href="https://ko-fi.com/post/Provide-Development-Hardware-A5C327LDRO"' in html, name
        assert html.index('class="support"') < html.index('</main>'), name

def test_page_images_exist():
    acc = json.loads((ROOT / 'downloads' / 'accessories' / 'accessories.json').read_text(encoding='utf-8'))
    wanted = {'images/accessories/' + i['image'] for i in acc['items']}
    for name in ('index.html', 'studio.html', 'guide.html', 'accessories.html'):
        wanted |= set(re.findall(r'images/(?:photos/)?[\w.-]+\.jpg', (ROOT / name).read_text(encoding='utf-8')))
    missing = sorted(p for p in wanted if not (ROOT / p).is_file())
    assert not missing, missing
    for p in wanted:
        assert (ROOT / p).stat().st_size < 600_000, p + ' is too large for the web; resize it'

def test_front_page_and_studio():
    home = (ROOT / 'index.html').read_text(encoding='utf-8')
    studio = (ROOT / 'studio.html').read_text(encoding='utf-8')
    assert 'studio-worker' not in home and 'bridge.js' not in home, 'front page must stay light'
    assert 'bridge.js' in studio and re.search(r'>Build [^<]*</span>', studio), 'studio keeps the app and build badge'
    for name in ('index.html', 'studio.html', 'guide.html', 'accessories.html', 'changelog.html', 'feedback.html'):
        page = (ROOT / name).read_text(encoding='utf-8')
        assert 'og:image' in page and '<meta name="description"' in page, name + ' needs share metadata'
        for href in re.findall(r'href="\./([\w-]+\.html)', page):
            assert (ROOT / href).is_file(), f'{name} links to missing {href}'
    catalog_brands = {p['manufacturer'] for p in g.CATALOG}
    for brand in catalog_brands:
        assert brand in home, 'front page supported-spools list is missing ' + brand
    assert (ROOT / '.github' / 'ISSUE_TEMPLATE' / 'spool-request.yml').is_file()

def test_feedback_page_and_prompt():
    studio = (ROOT / 'studio.html').read_text(encoding='utf-8')
    page = (ROOT / 'feedback.html').read_text(encoding='utf-8')
    # The studio offers the form only after the ZIP is downloaded (feedback.js listens on #download) and it starts hidden.
    assert re.search(r'<section id="feedbackPrompt" class="panel hidden"', studio) and 'data-source="download"' in studio
    assert 'src="./feedback.js' in studio and 'href="./feedback.css' in studio
    assert 'data-source="page"' in page and 'src="./feedback.js' in page and 'href="./feedback.css' in page
    for name in ('index.html', 'studio.html', 'guide.html', 'accessories.html', 'changelog.html'):
        assert 'feedback.html' in (ROOT / name).read_text(encoding='utf-8'), name + ' should link to the Feedback page'
    assert 'id="feedbackList"' in page and 'src="./feedback_list.js' in page, 'the Feedback page lists responses'
    assert 'feedback_list.js' not in studio, 'the studio only collects feedback, it does not list it'
    assert (ROOT / 'worker' / '0003_create_feedback.sql').is_file() and 'hidden' in (ROOT / 'worker' / '0004_add_feedback_hidden.sql').read_text(encoding='utf-8')
    # The studio privacy note must mention feedback now that it is collected.
    assert 'anonymous feedback' in studio

def test_changelog():
    import datetime, json
    data = json.loads((ROOT / 'changelog.json').read_text(encoding='utf-8'))
    entries = data['entries']
    assert entries, 'change log is empty'
    dates = []
    for e in entries:
        assert set(e) == {'date', 'kind', 'title', 'details'}, e
        datetime.date.fromisoformat(e['date'])
        assert e['kind'] in ('New', 'Improved', 'Fixed', 'Removed'), e
        assert e['title'].strip() and e['details'] and all(isinstance(x, str) and x.strip() for x in e['details']), e
        dates.append(e['date'])
    assert dates == sorted(dates, reverse=True), 'changelog.json entries must be newest first'
    page = (ROOT / 'changelog.html').read_text(encoding='utf-8')
    assert "fetch('./changelog.json'" in page and 'esc(' in page
    for name in ('index.html', 'studio.html', 'guide.html', 'accessories.html', '404.html'):
        assert 'changelog.html' in (ROOT / name).read_text(encoding='utf-8'), name + ' should link to the change log'

def test_catalog_names_are_safe_and_aliases_import():
    # A backslash in a name breaks the OpenSCAD label measurement (Review labels fails).
    names = {}
    for p in g.CATALOG:
        for v in (p['manufacturer'], p['filament_type'], p['color_name']):
            assert '\\' not in v and '"' not in v, 'unsafe character in ' + repr(v)
        names[(p['manufacturer'], p['filament_type'], p['color_name'])] = p['id']
    for p in g.CATALOG:
        for alias in p.get('label_aliases', []):
            assert tuple(alias) not in names or names[tuple(alias)] == p['id'], f'alias {alias} collides with another product'
    csv_text = 'manufacturer,filament_type,color_name,quantity\nBambu Lab,PLA Translucent,Cherry Pink,1\nCookiecad,PLA,Funfetti Clear with Rainbow Glitter,2\nAmolen,PLA Temp Color Change,Red to White,1\n'
    got = g.import_csv(csv_text)
    assert got['imported'] == 3 and not got['skipped'], got['skipped']
    picked = [(g.PRODUCTS[r['product']]['filament_type'], g.PRODUCTS[r['product']]['color_name']) for r in got['rows']]
    assert picked == [('PLA Clear', 'Cherry Pink'), ('PLA', 'Funfetti'), ('PLA Thermo', 'Red\u2192White')], picked

def test_clip_bodies_loaded_and_clean():
    """Each vendor ships its own flat, face-down body pair (clip only and with holder sleeve), merged into closed solids."""
    import struct
    sys.path.insert(0, str(ROOT / 'author'))
    import print_geometry
    assets = set(json.loads((ROOT / 'assets.json').read_text()))
    provenance = json.loads((ROOT / 'author' / 'Bodies_Provenance.json').read_text())
    stems = [spec['stem'] for spec in print_geometry.PROFILES.values()]
    assert len(set(stems)) == len(stems), 'every vendor needs its own body files'
    # The catalog's profiles are exactly the generator's profiles.
    used = {p['spool_profile'] for p in json.loads((ROOT / 'author' / 'Catalog.json').read_text())['products']}
    assert used == set(print_geometry.PROFILES), used ^ set(print_geometry.PROFILES)
    for profile, spec in print_geometry.PROFILES.items():
        for name in (spec['stem'] + '.stl', spec['stem'] + '_sleeve.stl'):
            # The browser fetches bodies through assets.json (Python) and by the name in the OpenSCAD code.
            assert f'author/{name}' in assets, f'assets.json does not list {name} ({profile})'
            assert name in provenance, f'Bodies_Provenance.json has no record of {name}'
            raw = (ROOT / 'author' / name).read_bytes(); n = struct.unpack_from('<I', raw, 80)[0]
            assert 84 + 50 * n == len(raw), f'{name} is not a binary STL'
            tris = [struct.unpack_from('<9f', raw, 84 + 50 * i + 12) for i in range(n)]
            pts = [t[i:i + 3] for t in tris for i in (0, 3, 6)]
            lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
            size = spec['size']
            assert abs(lo[2]) < 1e-3, f'{name}: front face must lie on z = 0'
            # Legs are only as tall as their fastener needs: the sleeve body sets the depth, the clip-only body is never taller.
            if name.endswith('_sleeve.stl'):
                assert abs(hi[2] - size[2]) < 2e-3, f'{name}: depth is not {size[2]}'
            else:
                assert hi[2] <= size[2] + 2e-3, f'{name}: taller than the profile depth {size[2]}'
            assert all(abs((hi[i] - lo[i]) - size[i]) < 2e-3 for i in range(2)), f'{name}: footprint is not {size[:2]}'
            assert all(abs(lo[i] + hi[i]) < 2e-3 for i in range(2)), f'{name}: body is not centred on X/Y'
            # Closed, consistently wound surface: every directed edge appears once, with its opposite.
            key = lambda p: tuple(p)   # shared corners were written from one vertex, so their float32 values are identical
            edges = {}
            for t in tris:
                v = [key(t[i:i + 3]) for i in (0, 3, 6)]
                for a, b in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])):
                    edges[(a, b)] = edges.get((a, b), 0) + 1
            assert all(c == 1 and (b, a) in edges for (a, b), c in edges.items()), f'{name} is not a closed surface'
            # The label face (z = 0) is the broad outside face and points toward -Z; the last check also catches
            # label-text shells left in a body (they would sit entirely inside the 0.6 mm inlay).
            area = 0.0
            for t in tris:
                if max(abs(t[2]), abs(t[5]), abs(t[8])) < 1e-4:
                    cross = (t[3] - t[0]) * (t[7] - t[1]) - (t[4] - t[1]) * (t[6] - t[0])
                    assert cross < 0, f'{name}: label face must point toward -Z'
                    area += abs(cross) / 2
            assert area > 1900, f'{name}: label face area {area:.0f} mm2 is too small'
            parent = {}
            def find(x):
                while parent.setdefault(x, x) != x:
                    parent[x] = parent[parent[x]]; x = parent[x]
                return x
            for t in tris:
                a, b, c = (key(t[i:i + 3]) for i in (0, 3, 6)); parent[find(b)] = find(a); parent[find(c)] = find(a)
            tops = {}
            for t in tris:
                r = find(key(t[0:3])); tops[r] = max(tops.get(r, -1e9), t[2], t[5], t[8])
            assert all(z > 0.61 for z in tops.values()), f'{name} contains label-text shells'

def test_label_styles_are_inlay_and_engraved_only():
    studio = (ROOT / 'studio.html').read_text(encoding='utf-8')
    assert 'value="modifier"' not in studio and 'value="part"' in studio and 'value="cut"' in studio
    try:
        g.validate(dict(rows=[dict(product=g.CATALOG[0]['id'], quantity=1)], settings=dict(printer='bambu-350x320', style='modifier')))
    except ValueError as e:
        assert 'label style' in str(e)
    else:
        raise AssertionError('the modifier label style must be rejected')

def test_nfc_pockets():
    import accessories, nfc
    assert nfc.validate_tag('25') == 25.0 and abs(nfc.diameter(25) - 25.4) < 1e-9
    for bad in ('x', 9, 26, True):
        try: nfc.validate_tag(bad)
        except ValueError: continue
        raise AssertionError(bad)
    assert not nfc.is_trimmed('Bambu Original', 25) and nfc.is_trimmed('Cookiecad', 25) and nfc.is_trimmed('Amolen 1kg', 25)
    assert not nfc.is_trimmed('Cookiecad', 15)
    assert 'intersection()' in nfc.sleeveless_cutter_scad('Cookiecad', 25) and 'intersection()' not in nfc.sleeveless_cutter_scad('Bambu Original', 25)
    for printer in ('bambu-350x320', 'bambu-180x180'):
        devices = accessories.validate_devices({'ams_2_pro': 1, 'spacepi_x4': 1} if printer == 'bambu-350x320' else {'ams_2_pro': 1})
        variants, plates = accessories.plan(devices, g.PRINTERS[printer], 0, 25.0)
        assert any(n == nfc.NAME for v in variants for n, _ in v['parts']), printer
        for v in variants:
            pockets = [m for n, m in v['parts'] if n == nfc.NAME]
            if not pockets: continue
            body = v['parts'][0][1][0]
            xs = [x for x, _, _ in body]; ys = [y for _, y, _ in body]
            for x, y, z in pockets[0][0]:
                assert min(xs) < x < max(xs) and min(ys) < y < max(ys) and -1e-6 <= z <= nfc.DEPTH + 1e-6, v['check']['lines']
    devices = accessories.validate_devices({'ams_2_pro': 1})
    off = accessories.plan(devices, g.PRINTERS['bambu-350x320'], 0)[0]
    assert not any(n == nfc.NAME for v in off for n, _ in v['parts'])

def test_printer_groups_are_by_brand_and_bed():
    seen = set()
    for gid, p in g.PRINTERS.items():
        assert gid == p['id'] and gid not in seen; seen.add(gid)
        assert p['brand'] in g.DEFAULT_FOR_BRAND, gid
        w, d, h = p['bed']
        assert gid.endswith(f'{w:g}x{d:g}') or '-dual' in gid, gid
        assert p['usable'][2] <= w and p['usable'][3] <= d and p['single'][2] <= w and p['single'][3] <= d, gid
        if p['brand'] == 'Bambu Lab':
            assert p['multi'] and (g.AUTHOR / 'Printer_Settings' / p['settings']).exists(), gid
        else:
            assert not p['multi'] and p['settings'] is None, gid
    assert {p['brand'] for p in g.PRINTERS.values()} == {'Bambu Lab', 'Creality', 'Elegoo', 'Anycubic', 'Snapmaker', 'Prusa'}
    for old, new in g.PRINTER_ALIASES.items():
        assert new in g.PRINTERS, old


def test_validate_picks_slicer_and_single_filament_style():
    rows = [dict(product=g.CATALOG[0]['id'], quantity=1)]
    s = g.validate(dict(rows=rows, settings=dict(printer='H2D')))['settings']          # old printer name from a saved draft
    assert (s['printer'], s['slicer'], s['multicolor']) == ('bambu-350x320', 'bambu_studio', 'yes')
    s = g.validate(dict(rows=rows, settings=dict(printer='prusa-250x210')))['settings']
    assert (s['slicer'], s['multicolor'], s['style']) == ('prusa', 'yes', 'part')
    s = g.validate(dict(rows=rows, settings=dict(printer='snapmaker-270x270')))['settings']
    assert (s['slicer'], s['multicolor'], s['style']) == ('snapmaker_orca', 'yes', 'part')
    s = g.validate(dict(rows=rows, settings=dict(printer='creality-220x220', multicolor='no', style='part')))['settings']
    assert (s['slicer'], s['style']) == ('creality_print', 'cut')                      # one filament: engraved
    s = g.validate(dict(rows=rows, settings=dict(printer='bambu-256x256', multicolor='no', style='part')))['settings']
    assert (s['multicolor'], s['style']) == ('yes', 'part')                            # Bambu groups always have a color system
    for bad in (dict(slicer='cura'), dict(multicolor='maybe'), dict(printer='nope')):
        try:
            g.validate(dict(rows=rows, settings=bad))
        except ValueError:
            continue
        raise AssertionError(bad)


def test_every_slicer_writes_a_matching_project():
    import tempfile, zipfile
    import xml.etree.ElementTree as ET
    import accessories
    from batch_export import write_batch
    tmp = Path(tempfile.mkdtemp())
    for gid in ('bambu-256x256', 'creality-220x220', 'elegoo-256x256', 'anycubic-255x255', 'snapmaker-270x270', 'snapmaker-300x200', 'prusa-250x210', 'prusa-180x180'):
        printer = g.PRINTERS[gid]
        for slicer in g.SLICERS:
            for multicolor in ('yes', 'no'):
                s = g.validate(dict(rows=[dict(product=g.CATALOG[0]['id'], quantity=1)],
                                    settings=dict(printer=gid, slicer=slicer, multicolor=multicolor, devices=dict(ams_2_pro=1, ams_ht=1))))['settings']
                variants, plates = accessories.plan(s['devices'], printer, 0)
                for n, p in enumerate(plates):
                    p['number'] = n + 1; p['origin'] = [n % 2 * printer['bed'][0] * 1.2, -(n // 2) * printer['bed'][1] * 1.2]
                out = tmp / f'{gid}-{slicer}-{multicolor}.3mf'
                write_batch(out, variants, plates, s, printer, g.AUTHOR, slicer)
                if g.SLICERS[slicer]['family'] == 'prusa' and len(plates) > 1:
                    files = sorted(tmp.glob(f'{gid}-{slicer}-{multicolor}_Plate_*.3mf'))
                    assert len(files) == len(plates) and not out.exists(), (gid, slicer)
                    for f in files:
                        with zipfile.ZipFile(f) as z:
                            assert z.testzip() is None and 'Metadata/Slic3r_PE.config' in z.namelist()
                    continue
                with zipfile.ZipFile(out) as z:
                    assert z.testzip() is None
                    name = f'{gid}/{slicer}/{multicolor}'
                    model = ET.fromstring(z.read('3D/3dmodel.model'))
                    ns = {'m': g.NS}
                    items = model.findall('.//m:build/m:item', ns) if model.tag.startswith('{') else model.findall('.//build/item')
                    assert len(items) == sum(len(p['items']) for p in plates), name
                    app = [e.text for e in model.iter() if e.get('name') == 'Application'][0]
                    assert app == g.SLICERS[slicer]['app'], name
                    family = g.SLICERS[slicer]['family']
                    if family == 'prusa':
                        ini = dict(l[2:].split(' = ', 1) for l in z.read('Metadata/Slic3r_PE.config').decode().splitlines())
                        w, d, _ = printer['bed']
                        assert ini['bed_shape'] == f'0x0,{w:g}x0,{w:g}x{d:g},0x{d:g}', name
                        cfg = ET.fromstring(z.read('Metadata/Slic3r_PE_model.config'))
                        for obj in cfg.findall('object'):
                            last = -1
                            for vol in obj.findall('volume'):
                                assert int(vol.get('firstid')) == last + 1, name
                                last = int(vol.get('lastid'))
                    else:
                        proj = json.loads(z.read('Metadata/project_settings.config'))
                        cfg = ET.fromstring(z.read('Metadata/model_settings.config'))
                        assert len(cfg.findall('plate')) == len(plates), name
                        slots = len(proj['filament_colour'])
                        assert slots >= 1 and (multicolor == 'yes' or printer['multi'] or slots == 1), name
                        if family == 'orca':
                            w, d, _ = printer['bed']
                            assert proj['printable_area'] == ['0x0', f'{w:g}x0', f'{w:g}x{d:g}', f'0x{d:g}'], name
                            assert len(proj['filament_type']) == slots and len(proj['nozzle_temperature']) == slots, name
                            assert len(proj['flush_volumes_matrix']) == slots * slots, name
                            assert len(proj['wipe_tower_x']) == len(plates), name


def test_orca_family_sleeve_projects_keep_manual_supports():
    """A slicer that swaps in the user's own print profile on load must still see Normal (Manual) supports as overrides."""
    from slicers import orca_settings
    support = json.loads((g.AUTHOR / 'Tested_Support_Settings.json').read_text())
    cfg = orca_settings([('A', '#000000'), ('B', '#00AE42')], [dict(tower=None)], dict(bed=[270, 270, 270]), support)
    assert (cfg['enable_support'], cfg['support_type']) == ('1', 'normal(manual)')
    overrides = cfg['different_settings_to_system'][0].split(';')
    assert {'enable_support', 'support_type'} <= set(overrides)
    assert len(cfg['different_settings_to_system']) == 4
    plain = orca_settings([('A', '#000000')], [dict(tower=None)], dict(bed=[270, 270, 270]))
    assert plain['enable_support'] == '0' and plain['different_settings_to_system'][0] == 'wall_generator'
    assert plain['wall_generator'] == cfg['wall_generator'] == 'arachne' and 'wall_generator' in overrides


def test_every_export_path_uses_the_arachne_wall_generator():
    """Arachne keeps the small label text clean; Bambu presets, Orca-family projects and PrusaSlicer projects must all ask for it."""
    for f in sorted((g.AUTHOR / 'Printer_Settings').glob('*.json')):
        assert json.loads(f.read_text())['wall_generator'] == 'arachne', f.name
    assert "'perimeter_generator': 'arachne'" in (g.AUTHOR / 'prusa_export.py').read_text()


def test_sleeve_objects_carry_their_own_manual_supports():
    """The U1 profile replaces project-level support settings, so Orca-family sleeve objects keep them per object."""
    import tempfile, zipfile
    import xml.etree.ElementTree as ET
    from batch_export import write_batch
    tri = ([(0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 10)], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
    check = dict(filament_roles=['Body', 'Text'], body_color='#000000', text_color='#00AE42', lines=['A', 'B', 'C'])
    plate = dict(number=1, name='Labels', tower=None, items=[dict(variant=0, x=10, y=10, w=20, h=20, rotated=False)], origin=[0, 0])
    tmp = Path(tempfile.mkdtemp())

    def object_meta(gid, slicer, parts):
        out = tmp / f'{gid}-{slicer}-{len(parts)}.3mf'
        var = dict(check=check, parts=parts, support_paint=[None] * 4)
        write_batch(out, [var], [plate], dict(multicolor='yes', style='part', holder_sleeve='yes'), g.PRINTERS[gid], g.AUTHOR, slicer)
        cfg = ET.fromstring(zipfile.ZipFile(out).read('Metadata/model_settings.config'))
        return {e.get('key'): e.get('value') for o in cfg.findall('object') for e in o.findall('metadata')}

    sleeve = [('Body', tri), ('Tunnel support blocker', tri)]
    for slicer in ('snapmaker_orca', 'orca', 'creality_print'):
        meta_ = object_meta('snapmaker-270x270', slicer, sleeve)
        assert (meta_.get('enable_support'), meta_.get('support_type')) == ('1', 'normal(manual)'), slicer
    assert 'enable_support' not in object_meta('snapmaker-270x270', 'snapmaker_orca', [('Body', tri)])   # no sleeve, no supports
    assert 'enable_support' not in object_meta('bambu-256x256', 'bambu_studio', sleeve)                  # Bambu writer unchanged


def test_advanced_spool_geometry():
    jayo = next(p for p in g.CATALOG if p['manufacturer'] == 'Jayo')
    # Every catalog geometry has a name; names and ids are both accepted.
    assert set(g.GEOMETRY_NAMES) == {p['spool_profile'] for p in g.CATALOG}
    assert g.geometry_profile('Bambu Lab') == g.geometry_profile('bambu original') == 'Bambu Original'
    assert g.geometry_profile('Nope') is None and g.geometry_profile('') is None
    # Override: Jayo text on a Bambu Lab clip. Choosing the manufacturer's own geometry is not an override.
    rows = g.validate(dict(rows=[dict(product=jayo['id'], quantity=2, spool_geometry='Bambu Original'),
                                 dict(product=jayo['id'], quantity=1, spool_geometry=jayo['spool_profile']),
                                 dict(product=jayo['id'], quantity=1)], settings={}))['rows']
    assert rows[0]['spool_profile'] == 'Bambu Original' and rows[0]['spool_geometry'] == 'Bambu Original'
    assert rows[1]['spool_profile'] == rows[2]['spool_profile'] == jayo['spool_profile']
    assert 'spool_geometry' not in rows[1] and 'spool_geometry' not in rows[2]
    try:
        g.validate(dict(rows=[dict(product=jayo['id'], quantity=1, spool_geometry='Made Up')], settings={}))
    except ValueError:
        pass
    else:
        raise AssertionError('an unknown spool geometry must be rejected')
    # CSV: optional column, by name; blank keeps the manufacturer's own spool; unknown names are skipped with a reason.
    line = f"{jayo['manufacturer']},{jayo['filament_type']},\"{jayo['color_name']}\""
    d = g.import_csv(f"manufacturer,filament_type,color_name,quantity,spool_geometry\n{line},2,Bambu Lab\n{line},1,\n{line},1,Nope\n")
    assert d['imported'] == 2 and len(d['skipped']) == 1 and 'Spool geometry' in d['skipped'][0]['reason']
    assert d['rows'][0]['spool_geometry'] == 'Bambu Original' and 'spool_geometry' not in d['rows'][1]
    # Saved batches keep the override.
    import batch_library
    kept = batch_library.clean_draft(dict(rows=[dict(product=jayo['id'], quantity=1, spool_geometry='Bambu Original')], settings={}), g.validate)
    assert kept['rows'][0]['spool_geometry'] == 'Bambu Original'
    studio = (ROOT / 'studio.html').read_text(encoding='utf-8')
    assert 'id="advanced"' in studio and 'Spool geometry<select data-field="spool_geometry">' in studio
    assert '<label>Filament manufacturer<select data-field="manufacturer">' in studio
    features = (ROOT / 'batch_features.js').read_text(encoding='utf-8')
    assert 'row.spool_geometry' in features and "'spool_geometry'" in features


if __name__ == '__main__':
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn(); print('PASS', name)
            except Exception as e:  # noqa: BLE001
                failures += 1; print('FAIL', name, '-', e)
    sys.exit(1 if failures else 0)
