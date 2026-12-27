"""Offline checks for tools/refresh_catalog.py (no network: a fake fetcher serves canned store pages).
  python tests/test_refresh.py      (needs Pillow, like the tool itself)
"""
import copy, io, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import refresh_catalog as rc  # noqa: E402
from PIL import Image  # noqa: E402

CATALOG = json.loads((ROOT / 'author' / 'Catalog.json').read_text())
# Start from a catalog that has no PETG Matte yet, whatever the real file lists today.
CATALOG['products'] = [p for p in CATALOG['products'] if not (p['manufacturer'] == 'Bambu Lab' and p['filament_type'] == 'PETG Matte')]


def png(rgb):
    b = io.BytesIO(); Image.new('RGBA', (20, 20), rgb + (255,)).save(b, 'PNG'); return b.getvalue()


def bambu_page(variants, swatches):
    group = {'@type': 'ProductGroup', 'name': 'Test', 'url': 'x', 'hasVariant': [
        {'name': f'{t} - {n}({c}) / Refill / 1kg', 'sku': s, 'offers': {'availability': 'https://schema.org/InStock'}} for t, n, c, s in variants]}
    lis = ''.join(f'<li value="{n}({c})"><img src="https://store.bblcdn.com/{c}.png"></li>' for t, n, c, s in variants if c in swatches)
    return f'<script type="application/ld+json">{json.dumps(group)}</script>{lis}'


class Fake:
    def __init__(self, files): self.files = files
    def text(self, url):
        if url not in self.files: raise rc.FetchError(url)
        return self.files[url]
    def bytes(self, url):
        if url not in self.files: raise rc.FetchError(url)
        return self.files[url]


def bambu_world(extra_variants=(), swatches=(35100,)):
    base = [('PETG Matte', 'White', '35100', '1'), *extra_variants]
    sw = {str(c) for c in swatches}
    files = {f'{rc.BAMBU_HOST}/sitemap_products_1.xml': '<loc>https://x/products/petg-matte</loc>',
             f'{rc.BAMBU_HOST}/products/petg-matte': bambu_page(base, sw), 'https://store.bblcdn.com/35100.png': png((255, 255, 255))}
    for _, _, c, _ in extra_variants: files[f'https://store.bblcdn.com/{c}.png'] = png((10, 20, 30))
    return files


def run_bambu(files, products=None):
    data = {'version': '3.7', 'updated': '2026-01-01', 'note': 'n', 'products': copy.deepcopy(products if products is not None else CATALOG['products'])}
    state = {}
    rep = rc.run(data, state, Fake(files), '2026-10-22', ['Bambu Lab'])
    return data, rep


def test_new_bambu_line_is_added_with_sampled_swatch():
    data, rep = run_bambu(bambu_world([('PETG Matte', 'Black', '35101', '2')], [35100, 35101]))
    new = [p for p in data['products'] if p['manufacturer'] == 'Bambu Lab' and p['filament_type'] == 'PETG Matte']
    assert {p['color_name'] for p in new} == {'White', 'Black'}, new
    assert {p['swatch'] for p in new} == {'#FFFFFF', '#0A141E'}
    assert data['version'] == '3.8' and data['updated'] == '2026-10-22'
    assert rep.added and not [e for e in rep.errors if 'petg-matte' in e]  # other pages are not served by the fake store


def test_second_run_adds_nothing():
    data, _ = run_bambu(bambu_world([('PETG Matte', 'Black', '35101', '2')], [35100, 35101]))
    again, rep = run_bambu(bambu_world([('PETG Matte', 'Black', '35101', '2')], [35100, 35101]), data['products'])
    assert len(again['products']) == len(data['products']) and not rep.added


def test_existing_entries_are_untouched_and_ids_unique():
    data, _ = run_bambu(bambu_world([('PETG Matte', 'Black', '35101', '2')], [35100, 35101]))
    strip = lambda e: {k: v for k, v in e.items() if k != 'shop_url'}   # the only field the refresh may add to an existing entry
    now = {e['id']: strip(e) for e in data['products']}
    assert all(now[e['id']] == strip(e) for e in CATALOG['products'])
    ids = [p['id'] for p in data['products']]
    assert len(ids) == len(set(ids))


def test_color_without_a_swatch_goes_to_review_not_catalog():
    data, rep = run_bambu(bambu_world([('PETG Matte', 'Zorp Zorp', '35999', '3')], [35100]))
    assert not any(p['color_name'] == 'Zorp Zorp' for p in data['products'])
    assert any('Zorp Zorp' in r for r in rep.review), rep.review


def test_unsafe_names_are_not_added():
    data, rep = run_bambu(bambu_world([('PETG Matte', 'Bad"Name', '35998', '4')], [35100, 35998]))
    assert not any('Bad' in p['color_name'] for p in data['products']) and rep.review


def test_one_vendor_failing_does_not_stop_the_others():
    data = {'version': '3.7', 'updated': 'x', 'note': 'n', 'products': copy.deepcopy(CATALOG['products'])}
    rep = rc.run(data, {}, Fake({}), '2026-10-22', ['Bambu Lab', 'Amolen'])
    assert len(rep.errors) == 2 and rep.failed_all and len(data['products']) == len(CATALOG['products'])


def test_swatch_sampling_reproduces_a_known_color():
    assert rc.sample_swatch(png((190, 225, 148))) == '#BEE194'


# ---- Sunlu: US rows only, exact links ---------------------------------------------------------------------------------
def sunlu_product(colors_us, colors_eu=(), materials=('Easy ABS',)):
    opts = [{'name': 'Shipment', 'position': 1}, {'name': 'Item', 'position': 2}, {'name': 'Color', 'position': 3}]
    variants, vid = [], 1000
    for ship, colors in (('Ship to USA', colors_us), ('Ship to Europe', colors_eu)):
        for mat in materials:
            for c in colors:
                vid += 1
                sku = 'DLZ-US-SL-EABS-%s-1KG' % c[:2].upper() if ship == 'Ship to USA' else 'DLZ-EU-SL-EABS-%s-1KG' % c[:2].upper()
                variants.append({'id': vid, 'title': f'{ship} / {mat} / {c}', 'option1': ship, 'option2': mat, 'option3': c, 'sku': sku, 'available': True})
    return {'handle': 'easy-abs', 'title': 'Easy ABS', 'options': opts, 'variants': variants}


def sunlu_run(live, existing_colors=('Black',), state=None):
    base = [{'id': f'sunlu-eabs-{c[:2].lower()}', 'manufacturer': 'Sunlu', 'filament_type': 'Easy ABS', 'color_name': c, 'spool_profile': 'Sunlu 1kg',
             'spool_weight_g': 1000, 'source': 'https://store.sunlu.com/products/easy-abs', 'source_date': 'x', 'swatch': '#141414',
             'source_color_name': c, 'source_variant_id': 1001, 'preview_palette': ['#141414'], 'swatch_method': 'm', 'available_at_refresh': True}
            for c in existing_colors]
    # name-matched swatches come from a color of the same name elsewhere in the catalog
    base += [dict(base[0], id='other-red', manufacturer='Other', color_name='Red', swatch='#CC0000', filament_type='PLA')]
    data = {'version': '3.7', 'updated': 'x', 'note': 'n', 'products': base}
    files = {'https://store.sunlu.com/products.json?limit=250&page=1': json.dumps({'products': live})}
    rep = rc.run(data, state if state is not None else {}, Fake(files), '2026-11-29', ['Sunlu'])
    return data, rep


def test_sunlu_adds_only_us_colors_and_links_the_variant():
    data, rep = sunlu_run([sunlu_product(['Black', 'Red'], ['Black', 'Red', 'Blue'])])
    new = [p for p in data['products'] if p['manufacturer'] == 'Sunlu' and p['color_name'] != 'Black']
    assert [p['color_name'] for p in new] == ['Red'], new          # Blue is Europe-only
    assert new[0]['shop_url'] == 'https://store.sunlu.com/products/easy-abs?variant=%d' % new[0]['source_variant_id']
    assert new[0]['id'] == 'sunlu-eabs-re' and new[0]['swatch'] == '#CC0000'


def test_variant_growth_counts_us_rows_only():
    state = {'snapshot_rule': 2}
    sunlu_run([sunlu_product(['Black'])], state=state)
    rep = sunlu_run([sunlu_product(['Black'], ['Black', 'Red', 'Blue'])], state=state)[1]
    assert not [r for r in rep.review if 'new US variants' in r], rep.review


def test_multi_material_product_is_listed_not_added():
    data, rep = sunlu_run([sunlu_product(['Black', 'Red'], materials=('Easy ABS', 'Easy ABS Pastel'))])
    assert not any(p['color_name'] == 'Red' and p['manufacturer'] == 'Sunlu' for p in data['products'])
    assert any('several materials' in r and 'Red' in r for r in rep.review), rep.review


def test_price_tiers_and_color_packs_are_not_colors():
    data, rep = sunlu_run([sunlu_product(['Black', 'Red', 'Black 1KG*3 (≈$11/kg)', 'Cyan+Magenta+White'])])
    assert {p['color_name'] for p in data['products'] if p['manufacturer'] == 'Sunlu'} == {'Black', 'Red'}


# ---- Chrome-fed vendors ------------------------------------------------------------------------------------------------
def browser_world(items, complete=False):
    base = {'id': 'inland-1', 'manufacturer': 'Inland', 'filament_type': 'PLA', 'color_name': 'Black', 'spool_profile': 'Inland 1kg',
            'spool_weight_g': 1000, 'source': 'https://www.microcenter.com/product/1', 'source_date': 'x', 'swatch': '#111111',
            'preview_palette': ['#111111'], 'swatch_method': 'm', 'available_at_refresh': True, 'source_sku': '1'}
    other = dict(base, id='x-red', manufacturer='Other', color_name='Red', swatch='#CC0000')
    data = {'version': '3.7', 'updated': 'x', 'note': 'n', 'products': [base, other]}
    rep = rc.run(data, {}, Fake({}), '2026-11-29', ['Inland'], {'Inland': {'vendor': 'Inland', 'complete': complete, 'items': items}})
    return data, rep


def test_browser_data_adds_new_color_with_the_page_as_the_link():
    data, rep = browser_world([
        {'url': 'https://www.microcenter.com/product/1', 'filament_type': 'PLA', 'color': 'Black', 'sku': '1'},
        {'url': 'https://www.microcenter.com/product/2', 'filament_type': 'PLA', 'color': 'Red', 'sku': '2'},
        {'url': 'https://www.microcenter.com/product/3', 'filament_type': 'PLA', 'color': 'Zorp', 'sku': '3'},
        {'url': 'https://www.microcenter.com/product/4', 'filament_type': 'PLA', 'color': 'Blue', 'form': 'refill'},
        {'url': 'https://www.microcenter.com/product/5', 'filament_type': 'Silk', 'color': 'Gold'},
        {'url': 'https://evil.example/product/6', 'filament_type': 'PLA', 'color': 'Pink'}])
    new = [p for p in data['products'] if p['manufacturer'] == 'Inland' and p['color_name'] != 'Black']
    assert [p['color_name'] for p in new] == ['Red'] and new[0]['shop_url'] == new[0]['source'] == 'https://www.microcenter.com/product/2'
    assert new[0]['id'] == 'inland-2' and new[0]['swatch'] == '#CC0000'
    text = '\n'.join(rep.review)
    assert 'Zorp' in text and 'Silk' in text and 'unexpected address' in text and 'Blue' not in text and 'Inland' in rep.browser_read


def test_browser_data_updates_a_renamed_page_link():
    data, rep = browser_world([{'url': 'https://www.microcenter.com/product/1-renamed', 'filament_type': 'PLA', 'color': 'Black'}], complete=True)
    black = next(p for p in data['products'] if p['manufacturer'] == 'Inland')
    assert black['shop_url'] == 'https://www.microcenter.com/product/1-renamed' and black['source'].endswith('/product/1')
    assert not any('were not on the pages read' in r for r in rep.review), rep.review   # found at its new address, so not missing


def test_browser_data_never_removes_and_reports_missing_when_complete():
    # a different color: Black at a new address would count as a renamed page, not as missing
    data, rep = browser_world([{'url': 'https://www.microcenter.com/product/9', 'filament_type': 'PLA', 'color': 'Red'}], complete=True)
    assert any(p['id'] == 'inland-1' for p in data['products'])
    assert any('were not on the pages read' in r and 'PLA Black' in r for r in rep.review), rep.review


def test_every_entry_gets_an_https_shop_link():
    data, _ = run_bambu(bambu_world([('PETG Matte', 'Black', '35101', '2')], [35100, 35101]))
    assert all(p['shop_url'] is None or p['shop_url'].startswith('https://') for p in data['products'])


def test_delisted_product_gets_no_link_instead_of_a_dead_one():
    data, _ = sunlu_run([dict(sunlu_product(['Black']), handle='something-else')])
    black = next(p for p in data['products'] if p['manufacturer'] == 'Sunlu')
    assert black['shop_url'] is None
    data, _ = sunlu_run([sunlu_product(['Black'])])
    black = next(p for p in data['products'] if p['manufacturer'] == 'Sunlu')
    assert black['shop_url'].endswith('/easy-abs?variant=1001')


if __name__ == '__main__':
    failures = 0
    for name, fn in list(globals().items()):
        if name.startswith('test_') and callable(fn):
            try:
                fn(); print('PASS', name)
            except Exception as e:  # noqa: BLE001
                failures += 1; print('FAIL', name, '-', repr(e))
    sys.exit(1 if failures else 0)
