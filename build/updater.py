#!/usr/bin/env python3
"""Щоденне оновлення сторінки «BTC Карта Цикла».
Використання:
  python3 -I updater.py extract page.html data.json      # дістати DATA з сторінки
  python3 -I updater.py inject  page.html data.json      # покласти DATA назад
  python3 -I updater.py forecast page.html               # порахувати прогноз (headless Chromium), вивести JSON
  python3 -I updater.py validate data.json               # перевірити дані
"""
import json, sys, asyncio, datetime as dt

OPEN = '<script id="data" type="application/json">\n'
CLOSE = '\n</script>'

def split(html):
    a = html.index(OPEN) + len(OPEN); b = html.index(CLOSE, a); return a, b

def extract(page, out):
    h = open(page).read(); a, b = split(h)
    json.dump(json.loads(h[a:b]), open(out, 'w'), ensure_ascii=False, indent=0)

def inject(page, src):
    h = open(page).read(); a, b = split(h); D = json.load(open(src))
    validate_obj(D)
    h = h[:a] + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + h[b:]
    open(page, 'w').write(h)

def validate_obj(D):
    days = D['day']; prev = None
    for k, hi, lo, c, v in days:
        d = dt.date.fromisoformat(k)
        assert hi >= c >= lo > 0, ('h>=c>=l нарушено', k)
        assert v is not None and v > 0, ('нет объёма', k)
        if prev: assert (d - prev).days == 1, ('пропуск/дубль дня', prev, d)
        prev = d
    for e in D['journal']:
        assert set(e['f']) >= {'7', '30', '90', '365'}, e
    keys = [e['d'] for e in D['journal']]; assert len(keys) == len(set(keys)), 'дубль даты в журнале'
    print('OK: дней', len(days), 'последний', days[-1][0], '· журнал', len(D['journal']), '· 4ч', len(D['h4']), '· выводы', len(D['lessons']))

STUB = "window.Chart=class{constructor(){}destroy(){}}"

async def forecast(page):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        for kw in ({'executable_path': '/usr/bin/google-chrome'}, {}):
            try: b = await p.chromium.launch(args=['--no-sandbox'], **kw); break
            except Exception: b = None
        pg = await b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        async def route(r):
            u = r.request.url
            if 'cdnjs' in u: return await r.fulfill(body=STUB, content_type='application/javascript')
            if u.startswith('file:'): return await r.continue_()
            return await r.abort()          # без мережі: прогноз лише з вбудованих даних
        await pg.route('**/*', route)
        import os
        await pg.goto('file://' + os.path.abspath(page)); await pg.wait_for_timeout(8000)
        rec = await pg.evaluate('window.__FC')
        await b.close()
        if errs: print('ПОМИЛКИ СТОРІНКИ:', errs, file=sys.stderr); sys.exit(1)
        print(json.dumps(rec, ensure_ascii=False))

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'extract': extract(sys.argv[2], sys.argv[3])
    elif cmd == 'inject': inject(sys.argv[2], sys.argv[3])
    elif cmd == 'validate': validate_obj(json.load(open(sys.argv[2])))
    elif cmd == 'forecast': asyncio.run(forecast(sys.argv[2]))
