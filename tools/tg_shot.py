# Скриншоты карты в Telegram (06.12.2026). Токен — только в секрете GitHub TG_TOKEN, в коде и в репозитории его нет.
# chat_id находится сам: бот читает последнее сообщение (/start) и запоминает id в кэше GitHub Actions (не в публичном репозитории).
import os, sys, json, asyncio, urllib.request, urllib.parse
TOKEN = os.environ.get('TG_TOKEN', '').strip()
if not TOKEN:
    print('TG_TOKEN не задан — пропускаю'); sys.exit(0)
API = f'https://api.telegram.org/bot{TOKEN}/'
CF = '.tg/chat'
KB='{"inline_keyboard":[[{"text":"📊 Открыть карту","url":"https://shinobi-ai.github.io/btc-data/"}]]}'
def call(m, data=None):
    with urllib.request.urlopen(API + m, data=urllib.parse.urlencode(data).encode() if data else None, timeout=30) as r:
        return json.load(r)
chat = os.environ.get('TG_CHAT', '').strip() or (open(CF).read().strip() if os.path.exists(CF) else '')
if not chat:
    # 13.12.2026: НЕ берём «последнего, кто написал боту» — так чужой мог бы перехватить посты. Чат закреплён: секрет TG_CHAT
    print('нет chat_id (секрет TG_CHAT пуст и кэша нет) — ничего не шлю'); sys.exit(0)
if os.environ.get('SHOW_CHAT', '') == '1':   # служебно: прислать номер чата в сам чат (не в публичные логи), чтобы вписать его в секрет
    call('sendMessage', {'chat_id': chat, 'text': f'🔒 Номер этого чата для секрета TG_CHAT: {chat}\n(GitHub → Settings → Secrets → Actions → TG_CHAT)'})
    print('номер чата отправлен в чат'); sys.exit(0)
from playwright.async_api import async_playwright
async def snap(pg, sels, path):
    # снимок области элемента через страницу (screenshot элемента ждёт «стабильности» и на живом графике может висеть)
    for sel in sels:
        el = await pg.query_selector(sel)
        if not el: continue
        try:
            await el.evaluate("e=>{e.scrollIntoView({block:'start'});window.scrollBy(0,-80)}"); await pg.wait_for_timeout(1500)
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
        # ждём, пока GitHub Pages выложит свежую сборку (день страницы = день в build/data.json), до 12 минут
        want = json.load(open('build/data.json'))['day'][-1][0] if os.path.exists('build/data.json') else None
        for _ in range(12):
            await pg.goto('https://shinobi-ai.github.io/btc-data/?t=' + str(int(__import__('time').time())), wait_until='load', timeout=90000); await pg.wait_for_timeout(8000)
            got = await pg.evaluate("DATA.day[DATA.day.length-1][0]")
            if not want or got >= want: break
            print('страница ещё старая', got, '→ жду', want); await pg.wait_for_timeout(52000)
        info = await pg.evaluate(JS_INFO)
        # дневной график PRO на весь экран — свечи, сигналы ★, MACD, ETF
        try:
            await pg.evaluate("(()=>{if(S.tf!=='1d'&&typeof setTf==='function')setTf('1d');})()")
        except Exception as e: print('tf:', e)
        await pg.wait_for_timeout(2500)
        try: await pg.click('[data-tf="1d"]'); await pg.wait_for_timeout(3000)
        except Exception as e: print('1Д:', e)
        # дневной график PRO целиком (свечи, сигналы ★, дельта, MACD, ETF), последние ~110 дней
        await pg.evaluate("(()=>{const R=S.view['1d'],t=i=>Math.floor(R[Math.max(0,Math.min(R.length-1,i))].t/1000);if(typeof PRO!=='undefined'&&PRO&&PRO.chart)PRO.chart.timeScale().setVisibleRange({from:t(R.length-110),to:t(R.length-1)+30*86400});})()"); await pg.wait_for_timeout(1500)
        await pg.mouse.move(2, 2); await pg.wait_for_timeout(500)
        await snap(pg, ['#pro', '#cbox'], 'shot_chart.png')
        await b.close(); return info
JS_INFO = r"""(()=>{const L=DATA.day[DATA.day.length-1],P=DATA.day[DATA.day.length-2],d=L[0];
  const R=S.view&&S.view['1d'];let sig=[];
  try{if(R&&R.length>60){const N=R.length,T=R.map(r=>r.t),old=ETFSEL['1d'];ETFSEL['1d']=[10,30];const ef=etfSeries(T,N,'1d');let X=etfCross(ef,N,3);ETFSEL['1d']=old;
    const EL=etfLongSet(R,X,'1d');if(EL.L.some(x=>x.k===N-1&&!x.bl))sig.push(['C★ LONG',1]);
    if(divFind(R,macdOf(R.map(r=>r.c)).m,3).some(x=>x.dir<0&&x.i===N-1))sig.push(['C★ SHORT',-1]);
    if(capShort(R).L.includes(N-1))sig.push(['E★ SHORT',-1]);if(capLong(R).L.includes(N-1))sig.push(['E★ LONG',1]);}}catch(e){}
  (DATA.sig_pf||[]).forEach(([sd,lb,dr])=>{if(sd===d)sig.push([lb,dr]);});   /* 13.12: ★ T3 и O — часть фаворита */
  sig=sig.map(([n,side])=>{let r=null;try{r=recommend(side)}catch(e){}return {n,side,st:r&&r.st,tk:r&&r.tk,rr:r&&r.rr};});
  const pos=(P,n)=>P&&P.open?{n,dir:P.open.dir,e:P.open.e,stop:P.open.stop,d:P.open.d}:{n};
  const nx=new Date(Date.parse(d+'T00:00:00Z')+864e5).toISOString().slice(0,10),nx2=new Date(Date.parse(d+'T00:00:00Z')+2*864e5).toISOString().slice(0,10);
  const ev=(DATA.cal||[]).filter(x=>(x.imp||0)>=3&&(x.d===nx||x.d===nx2)).map(x=>x.d.slice(8,10)+'.'+x.d.slice(5,7)+' '+x.e);
  return {d,c:Math.round(L[3]),ch:(L[3]/P[3]-1)*100,pos:(DATA.paper_pf?[...(DATA.paper_pf.open_all||[]),...(DATA.paper_pf.pending||[])].map(o=>({n:o.src,dir:o.dir,e:o.e,stop:o.stop,d:o.d})):[pos(DATA.paper_c,'C'),pos(DATA.paper_e,'E')]),sig,ev,nx};})()"""
info = asyncio.run(shots())
DF='.tgd/day'
# сигнал шлём В МОМЕНТ ПОЯВЛЕНИЯ: если дневной пост уже ушёл, а позже (данные ETF пришли позже) появился новый ★ —
# отдельное срочное сообщение со скрином. Каждый сигнал — один раз (.tgd/sigs).
SG='.tgd/sigs'; SENT=set(open(SG).read().split('\n')) if os.path.exists(SG) else set()
NEW=[x for x in info['sig'] if info['d']+':'+x['n'] not in SENT]
DONE=os.path.exists(DF) and open(DF).read().strip()==info['d']
FORCE=os.environ.get('FORCE','')=='1'
if DONE and not NEW and not FORCE:
    print('за', info['d'], 'уже отправлено, новых сигналов нет — пропускаю'); sys.exit(0)
ALERT=DONE and NEW and not FORCE
if os.environ.get('MARK_ONLY','')=='1':   # служебно: отметить день и сигналы как отправленные, ничего не слать
    os.makedirs('.tgd',exist_ok=True);open(DF,'w').write(info['d']);open(SG,'w').write('\n'.join(SENT|{info['d']+':'+x['n'] for x in info['sig']}))
    print('отмечено без отправки:',info['d']);sys.exit(0)
if ALERT: info['sig']=NEW
import html as H
WHY={'C★ LONG': 'потоки ETF 10/30 пересеклись вверх — фонды снова покупают', 'C★ SHORT': 'выдох↓: цена обновила максимум, а MACD нет — покупатели выдыхаются', 'E★ SHORT': 'капитуляция: приток в ETF (EMA20) упал в нижние 10% истории — фонды сливают', 'E★ LONG': 'фандинг за 7 дней ниже нуля — шорты перегружены, их начинают выносить', 'T3★ LONG': 'тренд: пробой 20-дн. максимума + MACD растёт, цена выше 200-дн. средней', 'T3★ SHORT': 'тренд: пробой 20-дн. минимума + MACD падает, медвежий режим', 'O★ SHORT': 'рост на плечах: цена +5% и открытый интерес +5% за 7 дней'}
f=lambda v:'$'+format(int(round(v)),',').replace(',',' ')
dd=lambda x:x[8:10]+'.'+x[5:7]
def ptxt(q):
    if not q.get('dir'):return f"{q['n']}: вне рынка"
    return f"{q['n']}: {'🟢 LONG' if q['dir']>0 else '🔴 SHORT'} с {dd(q['d'])}"+(f" по {f(q['e'])}, стоп {f(q['stop'])}" if q.get('e') else ' — вход на закрытии')
L=[f"🟠 <b>KAIROS · BTC</b>  {dd(info['d'])}.{info['d'][:4]}",f"<b>{f(info['c'])}</b>  ({info['ch']:+.1f}% за день)","",
   "<b>★ Фаворит C+E+T3+O</b> (один счёт, 1,5% на сделку)"]+([ptxt(q) for q in info['pos']] or ["все системы вне рынка"])
if info['sig']:
    L+=["","🚨 <b>НОВЫЙ СИГНАЛ</b> — вход на закрытии "+dd(info['nx'])]
    if any(e.startswith(dd(info['nx'])) for e in info['ev']):L.append("⛔ <b>День входа = день события (ФРС/CPI/NFP) — по правилу ПРОПУСК</b>")
    for x in info['sig']:
        L.append(f"<b>{'🟢' if x['side']>0 else '🔴'} {x['n']}</b> — {H.escape(WHY.get(x['n'],''))}")
        L.append("   "+(f"стоп {f(x['st'])} ({(x['st']/info['c']-1)*100:+.1f}%) · тейк {f(x['tk'])} ({(x['tk']/info['c']-1)*100:+.1f}%) · П/Р {x['rr']:.1f}" if x.get('st') else ''))
else:
    L+=["","Новых ★ сигналов нет — ждём."]
if info['ev']:L+=["","⛔ <b>Без новых входов:</b> "+'; '.join(H.escape(e) for e in info['ev'])]
if ALERT:  # срочное: только сигнал (причина, стоп, тейк, события), без сводки и новостей
    k=next(i for i,l in enumerate(L) if 'НОВЫЙ СИГНАЛ' in l)
    L=[f"🚨 <b>KAIROS · СИГНАЛ</b>  {dd(info['d'])}.{info['d'][:4]} · {f(info['c'])}",""]+L[k:]
try:
    if ALERT: raise StopIteration
    N=json.load(open('data/news_verified.json')).get('items',[])
    import datetime as _dt
    _lim=(_dt.datetime.utcnow()-_dt.timedelta(hours=36)).strftime('%Y-%m-%d %H:%M')
    N=[n for n in N if str(n.get('verdict','')).lower() in ('правда','подтверждено') and str(n.get('t',''))>=_lim]
    try:_sent={x[1] for e in json.load(open('data/news_tg.json')) for x in e.get('src',[]) if len(x)>1}
    except Exception:_sent=set()
    N=[n for n in N if n.get('link') not in _sent][:5]   # 13.12: что уже ушло в ленту новостей — в дневной пост не повторяем   # только свежие — старое не повторяем
    if N:
        L+=["","📰 <b>Проверено Kairos</b>"]
        for n in N:L.append(f"• {H.escape(n.get('title_ru') or n.get('title',''))} — <a href=\"{H.escape(n.get('link',''))}\">{H.escape(n.get('src',''))}</a>")
except StopIteration: pass
except Exception as e:print('новости:',e)
L+=["","<i>Вход только по ★. Карта:</i> shinobi-ai.github.io/btc-data"]
text='\n'.join(L)
import subprocess
out=subprocess.run(['curl','-s','-F',f'chat_id={chat}','-F','photo=@shot_chart.png','--form-string','reply_markup='+KB,'--form-string',f"caption=BTC 1Д · {dd(info['d'])} · {f(info['c'])}",API+'sendPhoto'],capture_output=True,text=True).stdout
print('график', 'ok' if '"ok":true' in out else out[:300])
if os.environ.get('PHOTO_ONLY','')=='1':   # 13.12: только скрин с кнопкой (ручной запуск), без текста и новостей; день не отмечаем
    sys.exit(0)
try:r=call('sendMessage',{'chat_id':chat,'text':text,'parse_mode':'HTML','disable_web_page_preview':'true','reply_markup':KB})
except Exception as e:
    import re;print('HTML не прошёл:',e);r=call('sendMessage',{'chat_id':chat,'text':re.sub('<[^>]+>','',text),'disable_web_page_preview':'true'})
print('текст', 'ok' if r.get('ok') else r)
os.makedirs('.tgd',exist_ok=True);open(DF,'w').write(info['d'])
open(SG,'w').write('\n'.join(SENT|{info['d']+':'+x['n'] for x in info['sig']}))
