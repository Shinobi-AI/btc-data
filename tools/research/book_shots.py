"""28.12.2026 (263): обновить скрины сайта в книге (Shinobi_Di: «в книге старые скрины, их нужно обновить»).
Снимает собранный index.html с локального сервера (python3 -m http.server 8768 из корня репозитория) на ширине телефона
420 px, DPR 2 (высота окна 2400 — чтобы липкая кнопка «Купить» не попадала в середину снимка;
график — отдельным запуском VH=844: высота графика считается от высоты экрана) — картинки 776 px шириной, как прежние. Новый демо-счёт под ником Shinobi_Di; для «Плана» — пример
$1 000 → $2 000 за 12 месяцев (как в подписи главы 13). Пишет прямо в book/img/*.webp.
Не трогает: ch15_tg (настоящий скрин Телеграма), ch10_dxy_* (скрины TradingView Shinobi_Di), ch3_katana_* (сняты 27.12 под
Катану). Запуск: VH=844 python3 tools/research/book_shots.py ch15_chart; затем python3 tools/research/book_shots.py — остальное
(без имён снимает всё; ch15_chart при высоте 2400 выходит слишком вытянутым)."""
import asyncio, os, sys
from playwright.async_api import async_playwright
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); OUT = os.path.join(ROOT, 'book', 'img')
URL = 'http://127.0.0.1:8768/index.html?t=shots'
HIDE = '#bnav,#moreSheet,#cdTag,.bnav{display:none!important}body{padding-bottom:0!important}'
NICK = "try{simLoad()}catch(e){};SIM.nick='Shinobi_Di';SIM.plan={goal:2000,months:12};try{simSave()}catch(e){}"
# имя, подготовка (JS), что снимать (CSS), высота не больше (css px), до какого элемента обрезать снизу (CSS или None)
SH = [
    ('ch15_chart', "setTab('map');try{if(S.tf!=='1d')setTf('1d')}catch(e){}", '.pane[data-t=map] .card', 560, None),
    ('ch15_levels', "setTab('how')", '#lvlMap', 420, None),
    ('ch15_sig', "setTab('sig')", '.pane[data-t=sig]', 705, None),
    ('ch15_kai', "setTab('kai')", '.pane[data-t=kai]', 930, None),
    ('ch15_obs', "setTab('kai');kaiGo('obs')", '.pane[data-t=kai]', 720, None),
    ('ch15_mac', "setTab('mac')", '.pane[data-t=mac]', 1180, None),   # 28.12 (270): плашка-вывод и график из четырёх полей
    ('ch15_news', "setTab('news')", '.pane[data-t=news]', 565, None),
    ('ch15_sim', NICK + ";setTab('sim');msGo('trade')", '.pane[data-t=sim]', 1022, None),
    ('ch15_plantab', NICK + ";setTab('sim');msGo('plan')", '.card.ms-plan', 1000, None),
    ('ch15_rp', "setTab('rp')", '.pane[data-t=rp]', 700, None),
    ('ch12_mirror', NICK + ";setTab('sim');msGo('trade')", '#mirTop', 1000, None),
    ('ch12_trade', NICK + ";setTab('sim');msGo('trade');setTimeout(()=>{try{simRobot()}catch(e){}},600)", '#simBox .card.ms-trade:nth-of-type(2)', 1400, '#simLite'),
    ('ch12_plan', NICK + ";setTab('sim');msGo('plan')", '.card.ms-plan', 520, None),
    ('ch12_pass', NICK + ";setTab('sim');msGo('pass')", '#mirPP', 640, None),
]
async def main(only):
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 420, 'height': int(os.environ.get('VH', 2400))}, device_scale_factor=2)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
        await pg.goto(URL, wait_until='load', timeout=90000); await pg.wait_for_timeout(5000); await pg.add_style_tag(content=HIDE)
        for name, prep, sel, mh, cut in SH:
            if only and name not in only: continue
            await pg.evaluate(f"()=>{{try{{{prep}}}catch(e){{console.log(e)}}}}"); await pg.wait_for_timeout(2500)
            el = await pg.query_selector(sel)
            if not el: print(name, 'нет элемента', sel); continue
            await el.evaluate("e=>e.scrollIntoView({block:'start'})"); await pg.wait_for_timeout(900)
            bb = await el.evaluate("e=>{const r=e.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height}}")   # снимаем всю страницу
            if not bb or bb['height'] < 40: print(name, 'пустой', bb); continue
            h = min(bb['height'], mh)
            if cut:
                c = await pg.query_selector(cut)
                cb = c and await c.evaluate("e=>{const r=e.getBoundingClientRect();return {y:r.y+scrollY}}")
                if cb and cb['y'] > bb['y']: h = min(h, cb['y'] - bb['y'] - 6)
            await pg.mouse.move(2, 2); png = f'/tmp/{name}.png'
            await pg.screenshot(path=png, full_page=True, clip={'x': bb['x'], 'y': bb['y'], 'width': bb['width'], 'height': h}, animations='disabled')
            im = Image.open(png).convert('RGB'); im.save(os.path.join(OUT, name + '.webp'), 'WEBP', quality=78, method=6)
            print(name, im.size, os.path.getsize(os.path.join(OUT, name + '.webp')) // 1024, 'КБ')
        print('ошибки страницы:', errs[:3]); await b.close()
asyncio.run(main(set(sys.argv[1:])))
