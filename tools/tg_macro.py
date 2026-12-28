# Скрин вкладки «🌍 Макро» в Telegram — только картинка с кнопкой, без новостей «Открыть карту». Запуск вручную (13.12.2026, просьба Shinobi_Di).
import os, sys, json, asyncio, subprocess
TOKEN = os.environ.get('TG_TOKEN', '').strip(); CHAT = os.environ.get('TG_CHAT', '').strip() or (open('.tg/chat').read().strip() if os.path.exists('.tg/chat') else '')
if not TOKEN or not CHAT: print('нет TG_TOKEN/TG_CHAT'); sys.exit(0)
API = f'https://api.telegram.org/bot{TOKEN}/'
KB = '{"inline_keyboard":[[{"text":"📊 Открыть карту","url":"https://shinobi-ai.github.io/btc-data/"}]]}'
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 420, 'height': 1800}, device_scale_factor=2)
        await pg.goto('https://shinobi-ai.github.io/btc-data/?t=' + str(int(__import__('time').time())), wait_until='load', timeout=90000)
        await pg.wait_for_timeout(7000); await pg.evaluate("setTab('mac')"); await pg.wait_for_timeout(5000)
        info = await pg.evaluate("(()=>{const C=DATA.compass||{};return {w:C.wind,upd:C.upd}})()")
        el = await pg.query_selector('#macBox'); await el.evaluate("e=>e.scrollIntoView({block:'start'})"); await pg.wait_for_timeout(1500)
        bb = await el.bounding_box()
        await pg.screenshot(path='shot_macro.png', clip={'x': bb['x'], 'y': bb['y'], 'width': bb['width'], 'height': min(bb['height'], 1750)}, timeout=60000, animations='disabled')
        await b.close(); return info
info = asyncio.run(main())
w = {1: 'деньги дешёвые · ветер попутный', -1: 'деньги дорогие · ветер встречный', 0: 'ветер не определён'}.get(info.get('w'), '—')   # 28.12 (275): одно состояние
out = subprocess.run(['curl', '-s', '-F', f'chat_id={CHAT}', '-F', 'photo=@shot_macro.png',
                      '--form-string', 'reply_markup=' + KB, '--form-string', f"caption=🌍 Макро · {w}", API + 'sendPhoto'],
                     capture_output=True, text=True).stdout
print('макро-скрин', 'ok' if '"ok":true' in out else out[:300])
