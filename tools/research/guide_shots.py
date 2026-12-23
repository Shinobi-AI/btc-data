# 23.12.2026: скрины живого сайта для главы-руководства книги (Shinobi_Di: «глава, как этим всем пользоваться, со скриншотами:
# индикатор, фаворит, карта, Зеркало, макро и ветер, совокупность, бот в Телеграме»). Снимает shinobi-ai.github.io/btc-data
# на ширине телефона (420, DPR 2). Итог: data/research/guide/*.webp — Kairos переносит нужные в book/img/.
import asyncio, os, subprocess, sys, time
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'playwright', 'pillow'], check=True)
subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, capture_output=True)
from playwright.async_api import async_playwright
from PIL import Image
OUT = 'data/research/guide'; os.makedirs(OUT, exist_ok=True)
HIDE = '#bnav,#moreSheet,#cdTag{display:none!important}body{padding-bottom:0!important}'
SH = [  # имя, подготовка (JS), что снимать (CSS), высота не больше (px)
    ('g_hero', "setTab('map')", '#side', 900),
    ('g_chart', "setTab('map');try{if(S.tf!=='1d')setTf('1d')}catch(e){}", '.pane[data-t=map] .card', 1500),
    ('g_levels', "setTab('how')", '#lvlMap', 1200),
    ('g_sig', "setTab('sig')", '.pane[data-t=sig]', 1300),
    ('g_kai', "setTab('kai')", '.pane[data-t=kai]', 1400),
    ('g_obs', "kaiGo('obs')", '.pane[data-t=kai]', 1600),
    ('g_mac', "setTab('mac')", '.pane[data-t=mac]', 1500),
    ('g_news', "setTab('news')", '.pane[data-t=news]', 1200),
    ('g_sim', "setTab('sim');try{msGo('trade')}catch(e){}", '.pane[data-t=sim]', 1500),
    ('g_rp', "setTab('rp')", '.pane[data-t=rp]', 1300),
    ('g_fc', "setTab('fc')", '.pane[data-t=fc]', 1200),
    ('g_w4', "setTab('w4')", '.pane[data-t=w4]', 1200),
]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 420, 'height': 1600}, device_scale_factor=2)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        await pg.goto('https://shinobi-ai.github.io/btc-data/?t=' + str(int(time.time())), wait_until='load', timeout=90000)
        await pg.wait_for_timeout(9000); await pg.add_style_tag(content=HIDE)
        for name, prep, sel, mh in SH:
            try:
                await pg.evaluate(f"()=>{{try{{{prep}}}catch(e){{console.log(e)}}}}"); await pg.wait_for_timeout(3500)
                el = await pg.query_selector(sel)
                if not el: print(name, 'нет элемента', sel); continue
                await el.evaluate("e=>{e.scrollIntoView({block:'start'})}"); await pg.wait_for_timeout(1200)
                bb = await el.bounding_box()
                if not bb or bb['height'] < 40: print(name, 'пустой', bb); continue
                await pg.mouse.move(2, 2)
                png = f'/tmp/{name}.png'
                await pg.screenshot(path=png, clip={'x': bb['x'], 'y': bb['y'], 'width': bb['width'], 'height': min(bb['height'], mh)}, timeout=60000, animations='disabled')
                im = Image.open(png).convert('RGB'); im.save(f'{OUT}/{name}.webp', 'WEBP', quality=78, method=6)
                print(name, im.size, os.path.getsize(f'{OUT}/{name}.webp') // 1024, 'КБ')
            except Exception as e: print(name, 'не вышел:', e)
        print('ошибки страницы:', errs[:5]); await b.close()
asyncio.run(main())
