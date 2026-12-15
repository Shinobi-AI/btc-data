# Автотесты уведомлений и статуса позиции (15.12.2026, аудит-PDF P0, три сценария):
#  1) цена «мигает» у порога до закрытия свечи → сигналов для Telegram не прибавляется (считаем только закрытую свечу);
#  2) повторный запуск бота после отправки → то же событие второй раз не отправляется;
#  3) стоп выбило ночью → сделка закрыта сразу, баланс учитывает убыток ОДИН раз — и до, и после записи роботом.
# Запуск: python3 tools/tests/test_alerts.py  (нужен playwright с chromium; страница — локальный index.html)
import asyncio, json, os, re, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = open(os.path.join(ROOT, 'tools', 'tg_shot.py'), encoding='utf-8').read()
JS = re.search(r'JS_INFO = r"""(.*?)"""', SRC, re.S).group(1)
fails = []
def ok(cond, msg):
    print(('✔ ' if cond else '✘ ') + msg)
    if not cond: fails.append(msg)

# ── 2) повтор после перезапуска: тот же код, что в tg_shot.py (EVK / NEWEV / запись .tgd/evs)
blk = SRC[SRC.index("EVF='.tgd/evs'"):SRC.index("DONE=")]
with tempfile.TemporaryDirectory() as td:
    cwd = os.getcwd(); os.chdir(td); os.makedirs('.tgd')
    info = {'evs': [{'n': 'E', 'how': 'стоп', 'x': 44587, 'u': -15.85, 'day': '2026-12-15', 'dir': 1, 'd': '2026-12-11', 'e': 46934}], 'ent': []}
    g = {'info': info, 'os': os}; exec(blk, g)
    ok(len(g['NEWEV']) == 1, 'первый запуск: событие стопа новое (1)')
    open(g['EVF'], 'w').write('\n'.join(g['EVS'] | {g['EVK'](x) for x in g['EVALL']}))   # как в конце tg_shot.py
    g2 = {'info': info, 'os': os}; exec(blk, g2)
    ok(len(g2['NEWEV']) == 0, 'перезапуск: то же событие повторно не отправляется (0)')
    os.chdir(cwd)

# ── 1) и 3) — на странице
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        async def page():
            pg = await b.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            stub = os.path.join(ROOT, 'tools', 'tests', 'chart_stub.js')
            async def h(r):
                u = r.request.url
                if 'cdnjs' in u and 'chart' in u.lower():
                    await r.fulfill(body=open(stub).read() if os.path.exists(stub) else 'window.Chart=function(){return{destroy(){},update(){}}};', content_type='application/javascript')
                elif u.startswith('file:'): await r.continue_()
                else: await r.abort()
            await pg.route('**/*', h); await pg.goto('file://' + os.path.join(ROOT, 'index.html')); await pg.wait_for_timeout(2500)
            return pg
        # 1) живая свеча мигает: 5 разных цен до закрытия — набор сигналов не меняется
        pg = await page()
        base = await pg.evaluate("(()=>{const i=" + JS + ";return JSON.stringify(i.sig.map(x=>x.n))})()")
        same = True
        for px in (0.94, 0.97, 1.0, 1.03, 1.06):
            r = await pg.evaluate("""(k)=>{const V=S.view&&S.view['1d'];if(!V)return null;const L=V[V.length-1],t=L.t+864e5;
                if(!S._t0)S._t0=V.length;V.length=S._t0;V.push({t,o:L.c,h:L.c*Math.max(k,1),l:L.c*Math.min(k,1),c:L.c*k,v:L.v,b:L.b});
                const i=""" + JS + """;return JSON.stringify(i.sig.map(x=>x.n))}""", px)
            if r is not None and r != base: same = False
        ok(same, 'мигание до закрытия: сигналов не прибавилось (' + base + ')')
        # проверка, что тест «зубастый»: сигнал, подложенный на ЖИВУЮ свечу, не считается, а на закрытую — считается
        live, closed = await pg.evaluate("""(()=>{const old=capLong,R=S.view['1d'],d=DATA.day[DATA.day.length-1][0];let K=-1;
            for(let i=R.length-1;i>=0;i--)if(new Date(R[i].t).toISOString().slice(0,10)===d){K=i;break;}
            capLong=X=>({L:[X.length-1]});const a=(""" + JS + """).sig.some(x=>x.n==='E★ LONG');
            capLong=X=>({L:[K]});const b=(""" + JS + """).sig.some(x=>x.n==='E★ LONG');capLong=old;return [a,b]})()""")
        ok(not live and closed, f'подложенный сигнал: на живой свече {"виден ✘" if live else "не виден"}, на закрытой {"виден" if closed else "не виден ✘"}')
        await pg.close()
        # 3) ночной стоп: вчера минимум ниже стопа, сегодня цена выше → закрыта сразу, баланс −1 раз
        pg = await page()
        o = await pg.evaluate("(DATA.paper_pf.open_all||[])[0]||null")
        if not o:
            print('· открытой позиции нет — сценарий 3 проверяю на искусственной сделке')
            await pg.evaluate("DATA.paper_pf.open_all=[{d:'2026-12-11',dir:1,e:46934,stop:44587,mg:60,fund:0,src:'E',why:'тест',hd:14,xd_plan:'2026-12-25',id:'E-2026-12-11-L'}];DATA.paper_pf.trades=[];DATA.paper_pf.bal=1000;DATA.paper_pf.checked='2026-12-14'")
        b0 = await pg.evaluate("DATA.paper_pf.bal")
        txt = await pg.evaluate("""(()=>{const o=DATA.paper_pf.open_all[0],ck=DATA.paper_pf.checked,d1=new Date(Date.parse(ck+'T00:00:00Z')+864e5),d2=new Date(+d1+864e5);
            S.daily=[{t:+d1,h:o.e,l:o.stop*0.98,c:o.stop*0.99},{t:+d2,h:o.e*1.02,l:o.stop*1.01,c:o.e*1.01}];S.lp={p:o.e*1.01};S.lpDay=d2.toISOString().slice(0,10);S.lpLo=o.stop*1.01;S.lpHi=o.e*1.02;
            setTab('kai');kaiRender();return document.getElementById('kaiBox').innerText})()""")
        CARD=re.compile(r'(LONG|SHORT) · ЗАКРЫТА ПО СТОПУ')   # сама карточка, не текст дневника
        ok(bool(CARD.search(txt)), 'ночной стоп: карточка сразу «закрыта по стопу», хотя цена вернулась выше')
        m = re.search(r'Баланс фаворита\s*\$([\d,]+)', txt); bal = int(m.group(1).replace(',', '')) if m else None
        ok(bal is not None and abs(bal - (b0 - 15.9)) < 2, f'ночной стоп: баланс {bal} ≈ {b0}−16 (убыток учтён один раз)')
        # робот записал сделку: она ушла из открытых в журнал — баланс тот же, второго списания нет
        txt2 = await pg.evaluate("""(()=>{const P=DATA.paper_pf,o=P.open_all.shift();P.trades=(P.trades||[]).concat([Object.assign({},o,{xd:'2026-12-15',x:o.stop,how:'стоп',pnl:-15.85,bal:P.bal-15.85})]);P.bal=+(P.bal-15.85).toFixed(2);P.checked='2026-12-15';
            kaiRender();return document.getElementById('kaiBox').innerText})()""")
        m2 = re.search(r'Баланс фаворита\s*\$([\d,]+)', txt2); bal2 = int(m2.group(1).replace(',', '')) if m2 else None
        ok(bal2 == bal and not CARD.search(txt2), f'после записи роботом: баланс {bal2} = {bal}, повторной карточки нет')
        await b.close()
        ok(not errs, 'ошибок на странице нет' + ('' if not errs else ': ' + '; '.join(errs[:3])))
asyncio.run(main())
print('ИТОГО:', 'всё прошло' if not fails else f'{len(fails)} провал(ов)'); sys.exit(1 if fails else 0)
