"""Run the static site in a local browser. Set BROWSER to chromium, firefox or webkit."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAPERS = json.loads((ROOT / 'publications.json').read_text(encoding='utf-8'))
BROWSER = os.environ.get('BROWSER', 'chromium')
SIZES = (320, 375, 390, 600, 601, 720, 721, 768, 875, 876, 1024, 1280, 1440)


class Handler(SimpleHTTPRequestHandler):
    """Cache old root-level scripts before visiting the redesigned site."""
    def log_message(self, *_args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/legacy-cache':
            mime, body = 'text/html', b'''<!doctype html><title>Old site</title>
              <link rel="stylesheet" href="/styles.css"><script src="/content.js"></script>
              <script src="/site.js"></script><script src="/orbit.js"></script>'''
        elif path == '/styles.css':
            mime, body = 'text/css', b'body{background:#0f172a}'
        elif path in ('/content.js', '/site.js', '/orbit.js'):
            mime, body = 'text/javascript', b'window.legacyCachedAsset=true;'
        else:
            return super().do_GET()
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'public, max-age=86400')
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def local_server():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def viewport(page, width):
    page.set_viewport_size({'width': width, 'height': 844 if width < 721 else 900})


def loaded(page):
    page.evaluate('document.fonts.ready')
    page.evaluate('() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))')


def layout(page):
    clipped = page.evaluate("""() => {
        const items = document.querySelectorAll(
          'main h1, main h2, main h3, main p:not(.sr-only), .teaser, .profile-links a, .resources, .dates, nav a, .tools button, #topic');
        return [...items].filter(e => {
          const box = e.getBoundingClientRect();
          return box.width && (box.left < -1 || box.right > innerWidth+1 || e.scrollWidth > e.clientWidth+2);
        }).map(e => e.outerHTML.slice(0,100));
    }""")
    assert not clipped, (page.viewport_size, clipped)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), page.viewport_size


def responsive(page, base):
    page.goto(base + '/legacy-cache')
    assert page.evaluate('window.legacyCachedAsset')
    for lang, title in [('en', 'Zeyang Bai'), ('zh', '白泽阳')]:
        page.goto(base + '/?lang=' + lang)
        assert not page.evaluate('window.legacyCachedAsset')
        assert page.title() == title
        assert page.locator('.bio.' + lang).is_visible()
        expect(page.locator('.mark')).to_have_accessible_name(
            'Zeyang Bai · Home' if lang == 'en' else '白泽阳 · 首页')
        assert page.locator('.paper').count() == len(PAPERS)
        assert page.locator('nav a[aria-current]').get_attribute('href') == '#about'
        assert page.locator('.site-header').evaluate('e => getComputedStyle(e).position') == 'sticky'
        assert page.locator('.profile-links a').count() == 4
        expect(page.locator('#lim .venue')).to_have_text('Pattern Recognition (Accepted)')
        for item in (page.locator('#stream3d .venue'), page.locator('.honors li').filter(has_text='Stream3D')):
            expect(item).to_contain_text('ECCV Workshop 2026')
            expect(item.locator('.distinction')).to_have_text('Award Candidate')
            expect(item.locator('a')).to_have_attribute('href', 'https://opensun3d.github.io/#winners')
        for width in SIZES:
            viewport(page, width)
            loaded(page)
            layout(page)
            assert page.locator('h1').bounding_box()['y'] < 180
            assert page.locator('#publications').bounding_box()['y'] < 780
            assert page.locator('.menu').is_visible() == (width <= 720)
            assert page.locator('#topic').is_visible() == (width <= 875)
            assert page.locator('.filters').is_visible() == (width > 875)
            image = page.locator('#kiwi .teaser').bounding_box()
            title_box = page.locator('#kiwi h3').bounding_box()
            if width <= 600:
                assert title_box['y'] + title_box['height'] < image['y']
            else:
                assert title_box['x'] > image['x'] + image['width']
        page.evaluate("""() => Promise.all([...document.images].map(img => {
            img.loading = 'eager'; return img.decode();
        }))""")
        assert page.evaluate('[...document.images].every(i => i.alt && i.naturalWidth)')
    print(f'PASS {2 * len(SIZES)} bilingual layouts, local images and legacy asset cache', flush=True)


def site_icons(page):
    # Check the background, the opening in the R, the gap between its legs and the stem.
    for url in page.evaluate("""() => [document.querySelector('.mark img').src,
                                       document.querySelector('link[rel="icon"]').href]"""):
        assert url.endswith('.svg')
        samples = page.evaluate("""async url => {
            const image = new Image();
            image.src = url;
            await image.decode();
            const canvas = document.createElement('canvas');
            canvas.width = image.naturalWidth;
            canvas.height = image.naturalHeight;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(image, 0, 0);
            return [[0,0], [.55,.31], [.5,.86], [.18,.46]].map(([x,y]) =>
                ctx.getImageData(x*canvas.width, y*canvas.height, 1, 1).data[3]);
        }""", url)
        assert samples == [0, 0, 0, 255], (url, samples)
    print('PASS transparent header logo and favicon', flush=True)


def publications(page, base):
    page.goto(base + '/?lang=en#publications')
    for work in PAPERS:
        row = page.locator('#' + work['id'])
        assert row.locator('h3').inner_text() == work['title']
        assert row.locator('.authors strong').inner_text().replace('\u00a0', ' ') == 'Zeyang Bai'
        assert row.locator('.authors sup').count() == work.get('equal', 0)
        assert row.locator('.resources a').evaluate_all('links => links.map(a => a.href)') == list(work['links'].values())
        expect(row.locator('.cite')).to_have_accessible_name(f"BibTeX ({work['name']})")
        assert work['venue'][0].format(year=work['year']) in row.locator('.venue').inner_text()
        assert row.locator('.summary').inner_text()
    assert '3DWM' in page.locator('#seeu .venue').inner_text()
    assert '2026' in page.locator('#experience').inner_text()
    assert 'MultiMedia Modeling' in page.locator('#service').inner_text()
    for width in (1280, 320):
        viewport(page, width)
        for topic in ['robotics', 'generation', 'reconstruction', 'vision', 'all']:
            button = page.locator(f'[data-filter="{topic}"]')
            if width > 875:
                button.focus()
                page.keyboard.press('Enter')
                expect(button).to_be_focused()
            else:
                page.locator('#topic').select_option(topic)
            visible = page.locator('.paper:not([hidden])').evaluate_all('els => els.map(e => e.id)')
            assert visible == [p['id'] for p in PAPERS if topic in ('all', p['topic'])]
            assert page.locator('.equal-note').is_visible() == any(p.get('equal') for p in PAPERS if p['id'] in visible)
            assert page.locator('#topic').input_value() == topic
            assert button.get_attribute('aria-pressed') == 'true'
            assert parse_qs(urlsplit(page.url).query).get('filter', ['all']) == [topic]
            assert urlsplit(page.url).fragment == 'publications'
            layout(page)
    page.locator('#topic').select_option('generation')
    page.locator('.language').click()
    page.reload()
    assert page.title() == '白泽阳'
    assert page.locator('#topic').input_value() == 'generation'
    assert page.locator('.paper:visible').get_attribute('id') == 'stream3d'
    page.goto(base + '/')
    assert page.title() == '白泽阳'
    page.locator('.theme').click()
    page.reload()
    assert page.locator('html').get_attribute('data-theme') == 'dark'
    assert page.locator('.theme').get_attribute('aria-pressed') == 'true'
    page.locator('.theme').click()
    print('PASS authors, resources, filters, URL state, language and theme persistence', flush=True)


def navigation(page, base):
    viewport(page, 390)
    for legacy, lang, anchor in [
        ('research.html?lang=zh&filter=vision', 'zh-CN', 'publications'),
        ('about.html?lang=en', 'en', 'about'),
        ('research.html?lang=en&filter=vision#seeu', 'en', 'seeu'),
        ('index.html?lang=zh#selected-research', 'zh-CN', 'publications'),
        ('index.html?lang=en#trajectory', 'en', 'experience')
    ]:
        page.goto(base + '/' + legacy)
        page.wait_for_url('**/index.html?*#' + anchor)
        loaded(page)
        assert page.locator('html').get_attribute('lang') == lang
        assert page.locator('#' + anchor).is_visible()
        top = page.locator('#' + anchor).bounding_box()['y']
        assert 47 <= top < 150, (legacy, top)
        if anchor == 'seeu':
            assert page.locator('#topic').input_value() == 'all'
    menu = page.locator('.menu')
    menu.focus()
    page.keyboard.press('Enter')
    expect(page.locator('nav a').first).to_be_focused()
    page.keyboard.press('Escape')
    expect(menu).to_be_focused()
    expect(menu).to_have_attribute('aria-expanded', 'false')
    menu.click()
    page.locator('nav [href="#publications"]').click()
    expect(menu).to_have_attribute('aria-expanded', 'false')
    assert page.locator('#publications').bounding_box()['y'] >= 55
    page.locator('.mark').click()
    expect(page.locator('nav a').first).to_have_attribute('aria-current', 'location')
    assert page.url.endswith('#about')
    menu.click()
    viewport(page, 1280)
    expect(menu).to_have_attribute('aria-expanded', 'false')
    for section in ['experience', 'service', 'about', 'publications']:
        link = page.locator(f'nav [href="#{section}"]')
        link.focus()
        page.keyboard.press('Enter')
        expect(link).to_have_attribute('aria-current', 'location')
        assert page.locator(f'#{section}').bounding_box()['y'] >= 65
    for anchor in ['#publications', '#graphsplat']:
        target = page.locator(anchor)
        target.evaluate("e => e.scrollIntoView()")
        loaded(page)
        before = target.bounding_box()['y']
        page.locator('.language').click()
        loaded(page)
        assert abs(target.bounding_box()['y'] - before) < 3
    page.locator('footer a').click()
    expect(page.locator('nav a').first).to_have_attribute('aria-current', 'location')
    print('PASS bookmarks, mobile keyboard navigation, active sections and reading position', flush=True)


def dialogs(page, base):
    viewport(page, 390)
    page.goto(base + '/?lang=en')
    dialog = page.locator('#preview')
    for work in PAPERS:
        paper = page.locator('#' + work['id'])
        teaser = paper.locator('.teaser')
        teaser.focus()
        page.keyboard.press('Enter')
        expect(dialog).to_be_visible()
        assert dialog.locator('h2').inner_text() == work['name']
        if 'video' in work:
            page.wait_for_function("document.querySelector('video').currentTime > 0")
            assert dialog.locator('video').evaluate(
                'v => v.muted && v.controls && !v.loop && v.videoWidth === 640 && !v.error')
        else:
            figure = dialog.locator('.figure-view')
            img = figure.locator('img')
            img.evaluate('i => i.decode()')
            assert img.evaluate('i => i.naturalWidth') == work['media'][1]
            img.click()
            expect(dialog.locator('.zoom')).to_have_attribute('aria-pressed', 'true')
            assert figure.evaluate('e => e.scrollWidth > e.clientWidth && e.scrollLeft > 0 && e.tabIndex === 0')
            left = figure.evaluate('e => e.scrollLeft')
            box = figure.bounding_box()
            y = box['y'] + box['height'] / 2
            page.mouse.move(box['x'] + 100, y)
            page.mouse.down()
            page.mouse.move(box['x'] + 170, y, steps=4)
            page.mouse.up()
            assert figure.evaluate('e => e.scrollLeft') < left - 55
            expect(dialog.locator('.zoom')).to_have_attribute('aria-pressed', 'true')
            dialog.locator('.zoom').click()
            assert figure.evaluate('e => e.scrollWidth === e.clientWidth')
        assert dialog.evaluate('e => e.scrollWidth === e.clientWidth')
        page.keyboard.press('Escape')
        expect(dialog).not_to_be_visible()
        expect(teaser).to_be_focused()

        paper.locator('.cite').click()
        bib = dialog.locator('pre').inner_text()
        assert work['bib']['key'] in bib and work['title'] in bib
        assert ' and '.join(work['authors']) in bib and work['links']['paper'] in bib
        if work['id'] == 'stream3d':
            assert 'booktitle = {ECCV Workshop' in bib and 'OpenSUN3D' in bib
            assert 'note = {Award Candidate}' in bib and 'CVPR' not in bib
        if work['id'] == 'lim':
            assert 'journal = {Pattern Recognition}' in bib and 'note =' not in bib
        dialog.locator('.close').click()
    if BROWSER == 'chromium':
        page.context.grant_permissions(['clipboard-read', 'clipboard-write'])
        page.locator('.language').click()
        page.locator('#stream3d .cite').click()
        bib = dialog.locator('pre').inner_text()
        assert 'ECCV Workshop' in bib and 'Award Candidate' in bib
        dialog.locator('.citation-actions button').click()
        expect(dialog.locator('.citation-actions button')).to_have_text('已复制')
        assert page.evaluate('navigator.clipboard.readText()') == bib
        with page.expect_download() as download:
            dialog.locator('a[download]').click()
        assert download.value.suggested_filename == 'stream3d.bib'
        assert download.value.path().read_text(encoding='utf-8').strip() == bib
        page.mouse.click(5, 5)
        expect(dialog).not_to_be_visible()
    print('PASS video playback, zoom, focus restoration and all six citations', flush=True)


def fallbacks(browser, page, base):
    viewport(page, 1280)
    page.goto(base + '/?lang=en')
    loaded(page)
    field = page.locator('#field')
    assert field.evaluate("""c => c.getContext('2d').getImageData(0,0,c.width,c.height)
        .data.some((v,i) => i % 4 === 3 && v > 0)""")
    if BROWSER == 'chromium':
        still = field.evaluate('c => c.toDataURL()')
        page.locator('.portrait').hover(position={'x': 65, 'y': 90})
        loaded(page)
        assert still == field.evaluate('c => c.toDataURL()')
        page.emulate_media(reduced_motion='no-preference')
        page.locator('.portrait').hover(position={'x': 150, 'y': 210})
        loaded(page)
        assert still != field.evaluate('c => c.toDataURL()')
        page.emulate_media(reduced_motion='reduce')
        loaded(page)
        assert still == field.evaluate('c => c.toDataURL()')
    fallback = page.context.new_page()
    fallback.add_init_script("""
        HTMLCanvasElement.prototype.getContext = () => null;
        Object.defineProperty(window, 'localStorage', {get: () => {throw Error('Storage blocked')}});
    """)
    fallback.goto(base + '/?lang=en')
    fallback.locator('.language').click()
    assert fallback.title() == '白泽阳'
    assert fallback.locator('.portrait img').is_visible()
    fallback.close()
    nojs = browser.new_page(java_script_enabled=False)
    viewport(nojs, 320)
    nojs.goto(base + '/')
    layout(nojs)
    assert nojs.locator('.paper:visible').count() == len(PAPERS)
    assert nojs.locator('.resources a:visible').count() > len(PAPERS)
    assert not nojs.locator('.js-only:visible').count()
    assert nojs.locator('nav').is_visible()
    nojs.close()
    print('PASS reduced motion and fallbacks with blocked storage, no Canvas or no JavaScript', flush=True)


def run():
    subprocess.run([sys.executable, str(ROOT / 'scripts/prepare_assets.py'), '--check'], check=True)
    assert (ROOT / 'CNAME').read_text().strip() == 'baizey.rvosuke.com'
    with local_server() as base, sync_playwright() as p:
        executable = os.environ.get(BROWSER.upper() + '_PATH')
        if BROWSER == 'chromium' and not executable:
            executable = shutil.which('chromium') or shutil.which('google-chrome')
        with getattr(p, BROWSER).launch(headless=True, executable_path=executable) as browser:
            print(f'Testing {BROWSER} {browser.version}', flush=True)
            context = browser.new_context(color_scheme='light', reduced_motion='reduce', locale='en-US')
            errors = []
            requests = []
            context.on('page', lambda child: child.on('pageerror', lambda error: errors.append(str(error))))
            context.on('request', lambda request: requests.append(request.url))
            context.on('response', lambda response: errors.append(response.url) if response.status >= 400 else None)
            page = context.new_page()
            page.set_default_timeout(7000)
            responsive(page, base)
            site_icons(page)
            assert not any(url.endswith('.mp4') for url in requests)
            cv = context.request.get(base + '/' + page.locator('[type="application/pdf"]').get_attribute('href'))
            assert cv.ok and cv.body().startswith(b'%PDF')
            publications(page, base)
            navigation(page, base)
            dialogs(page, base)
            fallbacks(browser, page, base)
            external = [url for url in requests if url.startswith('http') and not url.startswith(base + '/')]
            assert not external, external
            assert not errors, errors
            print('PASS PDF, domain, no external page dependencies or script errors', flush=True)


if __name__ == '__main__':
    run()
