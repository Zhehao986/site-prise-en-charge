#!/usr/bin/env python3
"""Check the built site in a real browser: every page, four languages, three screen widths.

    python3 src/check_site.py                    checks ../docs through a local web server
    python3 src/check_site.py https://obesinfo.ch/     checks a live address instead

Needs Playwright for Python and a Chrome it can start (CHROME=/path/to/chrome to point at one).
Exits with status 1 if anything is wrong.
"""
import asyncio
import functools
import http.server
import os
import sys
import threading

from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(os.path.dirname(HERE), 'docs')
FILES = ['index.html', 'calendrier.html', 'stylo.html', 'prise-en-charge.html', 'obesite.html', 'a-propos.html']
FORM = 'https://tally.so/r/e5EPZo'
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')

PROBE = """() => ({
  lang: document.documentElement.lang, title: document.title, h1: document.querySelector('h1').textContent.trim(),
  nav: Array.from(document.querySelectorAll('nav.site a')).map(a => [a.textContent, a.getAttribute('href'), a.getAttribute('aria-current')]),
  over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  empty: Array.from(document.querySelectorAll('[data-k],[data-i18n],[data-site]')).filter(n => !n.textContent.trim()).length,
  form: Array.from(document.querySelectorAll('a[href^="https://tally.so"]')).map(a => a.href),
  fonts: Array.from(document.fonts).filter(x => x.status === 'loaded').length,
  small: Array.from(document.querySelectorAll('nav.site a, footer a, .index a, .more')).filter(a => a.getBoundingClientRect().height < 44).length,
  robots: (document.querySelector('meta[name=robots]') || {}).content || '',
  draft: Array.from(document.querySelectorAll('.draft')).map(n => n.textContent.trim()),
  host: Array.from(document.querySelectorAll('[data-site="host"]')).map(n => n.textContent.trim())
})"""


def serve(directory):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=directory)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d/' % srv.server_address[1]


async def run(base, live):
    bad = 0
    seen = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        for f in FILES:
            for lang in ('fr', 'de', 'it', 'en'):
                for w in (320, 430, 1180):
                    pg = await b.new_page(viewport={'width': w, 'height': 900})
                    errs, outside, failed = [], [], []
                    pg.on('pageerror', lambda e: errs.append(str(e)))
                    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
                    pg.on('request', lambda r: outside.append(r.url) if not r.url.startswith(base) and not r.url.startswith('data:') else None)
                    pg.on('response', lambda r: failed.append((r.status, r.url)) if r.status >= 400 else None)
                    await pg.goto(base + f + '#' + lang, wait_until='load')
                    await pg.wait_for_timeout(250)
                    i = await pg.evaluate(PROBE)
                    cur = [n for n in i['nav'] if n[2] == 'page']
                    want_host = 1 if f in ('index.html', 'a-propos.html') else 0
                    ok = (i['lang'] == lang and i['title'] == i['h1'] and len(i['nav']) == len(FILES) and len(cur) == 1 and cur[0][1].startswith(f)
                          and all(n[1].endswith('#' + lang) for n in i['nav']) and i['over'] <= 0 and i['empty'] == 0 and i['form'] == [FORM]
                          and not errs and not outside and not failed and i['fonts'] >= 2 and i['small'] == 0 and len(i['host']) == want_host)
                    if not ok:
                        bad += 1
                        print('PROBLEM', f, lang, w, i, errs, outside, failed)
                    seen[(f, lang)] = (i['title'], i['robots'], i['draft'], i['host'])
                    await pg.close()
        # the language must follow the reader from page to page
        pg = await b.new_page(viewport={'width': 430, 'height': 900})
        await pg.goto(base + 'index.html#de', wait_until='load'); await pg.wait_for_timeout(200)
        await pg.click('.index a[data-file="calendrier.html"]'); await pg.wait_for_load_state('load'); await pg.wait_for_timeout(200)
        step1 = await pg.evaluate('document.documentElement.lang')
        await pg.click('#lang-it'); await pg.wait_for_timeout(150)
        await pg.click('nav.site a[data-file="a-propos.html"]'); await pg.wait_for_load_state('load'); await pg.wait_for_timeout(200)
        step2 = await pg.evaluate('document.documentElement.lang')
        if (step1, step2) != ('de', 'it') or not pg.url.endswith('a-propos.html#it'):
            bad += 1; print('PROBLEM language does not follow', step1, step2, pg.url)
        # the two tools still work
        await pg.goto(base + 'calendrier.html#fr', wait_until='load'); await pg.wait_for_timeout(200)
        await pg.fill('#start', '2026-09-07'); await pg.dispatch_event('#start', 'change'); await pg.wait_for_timeout(200)
        if '28 d\u00e9cembre 2026' not in await pg.inner_text('main'):
            bad += 1; print('PROBLEM calendar: start 7 Sept 2026 should give a 16-week check on 28 December 2026')
        await pg.goto(base + 'stylo.html#de', wait_until='load'); await pg.wait_for_timeout(200)
        await pg.click('label[for="p-m75"]'); await pg.wait_for_timeout(150)
        href = await pg.get_attribute('#res-link', 'href')
        if href != 'https://compendium.ch/product/1645799-mounjaro-kwikpen-inj-los-7-5-mg-0-6ml-fertpen/mpub':
            bad += 1; print('PROBLEM pen page link', href)
        await pg.close()
        await b.close()
    for lang in ('fr', 'de', 'it', 'en'):
        t = seen[('index.html', lang)]
        print('home', lang, '|', t[0], '| robots:', t[1] or 'none', '| stamp:', (t[2] or ['none'])[0])
    print('checked', base, '-', len(FILES), 'pages x 4 languages x 3 widths; problems:', bad)
    return bad


def main():
    if len(sys.argv) > 1:
        base, live = sys.argv[1].rstrip('/') + '/', True
    else:
        _, base = serve(DOCS)
        live = False
    sys.exit(1 if asyncio.run(run(base, live)) else 0)


if __name__ == '__main__':
    main()
