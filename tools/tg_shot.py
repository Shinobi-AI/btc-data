# Скриншоты карты в Telegram (06.12.2026). Токен — только в секрете GitHub TG_TOKEN, в коде и в репозитории его нет.
# chat_id находится сам: бот читает последнее сообщение (/start) и запоминает id в кэше GitHub Actions (не в публичном репозитории).
import os, sys, json, asyncio, urllib.request, urllib.parse
TOKEN = os.environ.get('TG_TOKEN', '').strip()
if not TOKEN:
    print('TG_TOKEN не задан — пропускаю'); sys.exit(0)
API = f'https://api.telegram.org/bot{TOKEN}/'
CF = '.tg/chat'
def call(m, data=None):
    with urllib.request.urlopen(API + m, data=urllib.parse.urlencode(data).encode() if data else None, timeout=30) as r:
        return json.load(r)
chat = os.environ.get('TG_CHAT', '').strip() or (open(CF).read().strip() if os.path.exists(CF) else '')
if not chat:
    up = call('getUpdates').get('result', [])
    ids = [u[k]['chat']['id'] for u in up for k in ('message', 'my_chat_member') if k in u]
    if not ids:
        print('нет chat_id: открой бота в Telegram и нажми Start, потом перезапусти'); sys.exit(0)
    chat = str(ids[-1]); os.makedirs('.tg', exist_ok=True); open(CF, 'w').write(chat)
from playwright.async_api import async_playwright
async def snap(pg, sels, path):
    # снимок области элемента через страницу (screenshot элемента ждёт «стабильности» и на живом графике может висеть)
    for sel in sels:
        el = await pg.query_selector(sel)
        if not el: continue
        try:
            await el.evaluate("e=>e.scrollIntoView({block:'start'})"); await pg.wait_for_timeout(1500)
            b = await el.bounding_box()
            if b and b['width'] > 50 and b['height'] > 50:
                h = min(b['height'], 1800)
                await pg.set_viewport_size({'width': 420, 'height': int(max(900, h + 20))}); await pg.wait_for_timeout(800)
                b = await el.bounding_box()
                await pg.screenshot(path=path, clip={'x': b['x'], 'y': b['y'], 'width': b['width'], 'height': min(b['height'], h)}, timeout=60000, animations='disabled'); return
        except Exception as e:
            print('снимок', sel, 'не вышел:', e)
    await pg.screenshot(path=path, timeout=60000)
async def shots():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 420, 'height': 900}, device_scale_factor=2)
        await pg.goto('https://shinobi-ai.github.io/btc-data/', wait_until='load', timeout=90000); await pg.wait_for_timeout(8000)
        info = await pg.evaluate("""(()=>{const L=DATA.day[DATA.day.length-1],d=L[0];
          const st=(P,n)=>P&&P.open?`${n}: ${P.open.dir>0?'LONG':'SHORT'}${P.open.e==null?' (вход на закрытии)':' с '+P.open.d+' по $'+P.open.e}`:`${n}: вне рынка`;
          return {d,c:Math.round(L[3]),pos:st(DATA.paper_c,'C')+' · '+st(DATA.paper_e,'E')};})()""")
        await snap(pg, ['#pro', '#cbox'], 'shot_chart.png')
        await pg.evaluate("setTab('sig')"); await pg.wait_for_timeout(1500)
        await snap(pg, ['.sig'], 'shot_fav.png')
        await b.close(); return info
info = asyncio.run(shots())
cap = f"BTC 1Д · {info['d']} · ${info['c']:,}\n★ Фаворит C + E: {info['pos']}\nВход только по ★, на закрытии следующего дня. shinobi-ai.github.io/btc-data"
for f, c in (('shot_chart.png', cap), ('shot_fav.png', None)):
    import subprocess
    args = ['curl', '-s', '-F', f'chat_id={chat}', '-F', f'photo=@{f}'] + (['--form-string', f'caption={c}'] if c else []) + [API + 'sendPhoto']
    out = subprocess.run(args, capture_output=True, text=True).stdout
    print(f, 'ok' if '"ok":true' in out else out[:300])
