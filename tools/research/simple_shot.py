# 24.12.2026 (125): проверка «Простого вида» на живом сайте — график до и после нажатия, ошибки страницы. Итог: data/research/guide/simple_*.webp
import asyncio, os, subprocess, sys, time
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'playwright', 'pillow'], check=True)
subprocess.run([sys.executable, '-m', 'playwright', 'install', '--with-deps', 'chromium'], check=True, capture_output=True)
from playwright.async_api import async_playwright
from PIL import Image
OUT = 'data/research/guide'; os.makedirs(OUT, exist_ok=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 400, 'height': 1600}, device_scale_factor=2)
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        await pg.goto('https://shinobi-ai.github.io/btc-data/?t=' + str(int(time.time())), wait_until='load', timeout=90000)
        await pg.wait_for_timeout(10000)
        print('кнопки:', await pg.evaluate("[!!document.getElementById('startBtn'),!!document.getElementById('simpBtn')]"))
        for nm in ('full', 'simple'):
            if nm == 'simple': await pg.evaluate("()=>document.getElementById('simpBtn').click()"); await pg.wait_for_timeout(2500)
            el = await pg.query_selector('#pro'); await el.evaluate("e=>e.scrollIntoView({block:'start'})"); await pg.wait_for_timeout(1200)
            bb = await el.bounding_box(); png = f'/tmp/s_{nm}.png'
            await pg.screenshot(path=png, clip={'x': bb['x'], 'y': bb['y'], 'width': bb['width'], 'height': min(bb['height'], 760)})
            Image.open(png).convert('RGB').save(f'{OUT}/simple_{nm}.webp', 'WEBP', quality=75)
        print('слои после:', await pg.evaluate("[S.macd,S.etf,S.div,S.rng,S.tl,!!S.simple]"))
        print('ошибки страницы:', errs[:5]); await b.close()
asyncio.run(main())
