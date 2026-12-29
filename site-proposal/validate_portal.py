"""Exercise the published tree at its real subpath, including non-JS access."""
import json
import re
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from jsonschema import Draft202012Validator
from playwright.sync_api import sync_playwright
from lxml import html


def read(path):
    return json.loads(path.read_text())


root=Path('public').resolve()
for edition in ('latest','dev'):
    pin='4.34.0-rc2'
    expected=edition=='dev' or pin in read(root/'latest/cli.json')['lean_versions']
    assert (pin in read(root/edition/'cli.json')['lean_versions'])==expected
    assert (pin in (root/edition/'reference/compatibility/index.html').read_text())==expected
versions=read(root/'versions.json')
for prefix in ['', 'latest/', *versions['editions'].values()]:
    folder=root/prefix
    samples=read(folder/'examples.json')['receipts']
    for name,sample in samples.items():
        schema=read(folder/'schemas'/f'{name}.json')
        Draft202012Validator.check_schema(schema)
        validator=Draft202012Validator(schema)
        validator.validate(sample)
        for other,row in samples.items():
            if other!=name: assert not validator.is_valid(row),(name,other)
    for cmd,options in read(folder/'cli.json')['commands'].items():
        text=(folder/'reference/cli'/cmd/'index.md').read_text()
        for key,item in options.items():
            assert ('### '+key+'\n') in text and item['description'].split('.')[0].split('--')[0].strip()[:30] in text.replace('`',''),(cmd,key)
    assert (folder/'pagefind/pagefind.js').is_file()

for path in re.findall(r'https://obartra.github.io/proof-reducer/([^)]*)',Path('README.md').read_text()):
    dest,_,frag=path.partition('#')
    target=root/dest
    if target.is_dir(): target=target/'index.html'
    if target.is_file(): text=target.read_text()
    else:
        # Older editions are not rebuilt. They stay in the published archive.
        assert re.match(r'v/\d+\.\d+\.\d+/',dest),path
        if dest.endswith('/'): dest+='index.html'
        text=subprocess.run(['git','show','origin/gh-pages:'+dest],check=True,capture_output=True,text=True).stdout
    if frag:assert f'id="{frag}"' in text

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass


with TemporaryDirectory() as tmp,sync_playwright() as api:
    Path(tmp,'proof-reducer').symlink_to(root,target_is_directory=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=tmp))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    site=f'http://127.0.0.1:{server.server_port}/proof-reducer/'
    browser=api.chromium.launch()
    errors=[]
    routes=sorted({urlsplit(r['url']).path.removeprefix('/proof-reducer/') for r in read(root/'search.json')})
    for width,theme in [(320,'light'),(390,'dark'),(981,'light'),(1280,'dark')]:
        page=browser.new_page(viewport={'width':width,'height':800},color_scheme=theme,reduced_motion='reduce')
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        for route in routes:
            page.goto(site+route)
            page.evaluate('document.fonts.ready')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(route,width)
            assert page.locator('h1').count()==1
            assert page.locator('header nav a').count()==4
            assert page.locator('header nav [aria-current]').count()==int(bool(route) and not route.startswith('project/'))
            if route=='benchmarks/nfweakpartition/':
                table=page.locator('.fresh-replay')
                assert table.locator('tbody th').all_text_contents()==['Equivalence','NotWPP','Submission']
                assert table.locator('tbody th').evaluate_all(
                    "cells => cells.every(c => getComputedStyle(c).whiteSpace === 'nowrap')")
                if width <= 390:
                    assert table.evaluate("el => {el.scrollLeft = el.scrollWidth; return el.scrollLeft > 0}")
            if route=='benchmarks/':
                assert page.locator('.result').count()==len(read(Path('site-proposal/results.json')))
            if route=='verification/' and width>980:
                assert page.locator('#build-and-replay h2').bounding_box()['y']<650
            md=(root/route/'index.md').read_text()
            for cmd in page.locator('main pre').all_text_contents():
                assert cmd.strip() in md,(route,cmd)
        page.goto(site+'docs/')
        page.keyboard.press('/')
        query=page.get_by_role('searchbox')
        for q,suffix in [('--trim-imports','/trim/#trim-imports'),('gate_tier','/report-json/#gate_tier'),
                         ('disk space','/troubleshooting/#disk'),('resume','/troubleshooting/#resume')]:
            query.fill(q)
            page.wait_for_function("s=>document.querySelector('#matches a')?.href.endsWith(s)",arg=suffix)
        page.keyboard.press('Escape')
        page.locator('#search').wait_for(state='hidden',timeout=2000)
        assert not page.locator('#search').is_visible()
        page.keyboard.press('Control+k')
        query.fill('--trim-imports')
        page.wait_for_selector('#matches a[href$="/trim/#trim-imports"]')
        page.keyboard.press('Enter')
        page.wait_for_url('**/trim/#trim-imports')
        # A link to a folded option shows it.
        page.goto(site+'reference/cli/trim/#stream-threshold')
        page.locator('#stream-threshold').wait_for(state='visible')
        page.goto(site+'reference/cli/trim/#trim-imports')
        page.select_option('#edition','dev')
        page.wait_for_url('**/dev/reference/cli/trim/#trim-imports')
        page.locator('#theme').click()
        assert page.locator('html').get_attribute('data-theme')!=theme
        page.close()
    page=browser.new_page()
    page.route('**/versions.json',lambda route:route.abort())
    page.goto(site+'reference/cli/trim/')
    # The version menu cannot navigate before its list loads, so it must not accept a choice.
    assert page.locator('#edition').is_disabled()
    page.close()
    # Development pages become the stable pages at the next release.
    page=browser.new_page(viewport={'width':1280,'height':800})
    page.on('pageerror',lambda exc:errors.append(page.url+' '+str(exc)))
    for route in sorted({urlsplit(r['url']).path.removeprefix('/proof-reducer/') for r in read(root/'dev/search.json')}):
        page.goto(site+route)
        page.wait_for_load_state('networkidle')
        for block in page.locator('.block').all():
            assert (block.locator('.copy').get_attribute('aria-label') or '').startswith('Copy '),route
    page.close()
    page=browser.new_page(java_script_enabled=False)
    page.goto(site+'reference/cli/trim/')
    assert page.locator('#trim-imports').is_visible()
    page.locator('.more summary').click()
    assert page.locator('#slow').is_visible()
    assert page.locator('.siblings').is_visible()
    page.set_viewport_size({'width':390,'height':800})
    menu=page.locator('.section-menu')
    assert menu.locator('nav').is_hidden()
    menu.locator('summary').press('Enter')
    assert menu.locator('nav').is_visible()
    assert menu.locator('a').all_text_contents()==page.locator('.siblings a').all_text_contents()
    menu.locator('summary').press('Space')
    assert menu.locator('nav').is_hidden()
    browser.close()
    server.shutdown()
    assert not errors,errors
    print('Passed',len(routes)*4,'layouts and integration checks')
