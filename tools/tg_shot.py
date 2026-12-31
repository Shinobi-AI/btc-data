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
    # 20.12 (51): нижнее меню телефона (fixed) и шторку на снимок не берём — иначе закроют низ графика
    try: await pg.add_style_tag(content='#bnav,#moreSheet,#cdTag{display:none!important}body{padding-bottom:0!important}')
    except Exception: pass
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
        # 15.12: свечи робота (в т.ч. текущий незакрытый день) — запасной источник для статуса позиций
        try:
            import csv as _csv,datetime as _dt
            _rows=[r for r in _csv.reader(open('data/btc_daily.csv')) if r and r[0][:2]=='20'][-40:]
            DY=[{'t':int(_dt.datetime.fromisoformat(r[0]).replace(tzinfo=_dt.timezone.utc).timestamp()*1000),'h':float(r[2]),'l':float(r[3]),'c':float(r[4])} for r in _rows]
            await pg.evaluate("d=>{window.__DAILY=d}", DY)
        except Exception as e: print('свечи робота:', e)
        try: await pg.wait_for_function("()=>{try{return !!(S.lp&&S.lp.p)}catch(e){return false}}", timeout=25000)   # 23.12: дождаться живой цены
        except Exception: print('живая цена не пришла — в выпуске будет только закрытие дня')
        info = await pg.evaluate(JS_INFO)
        # дневной график PRO на весь экран — свечи, MACD, ETF.
        # 22.12 (Shinobi_Di: «из сигналов лонг/шорт в публичных постах надо убрать»): стрелки ★, сделки робота и отпечатки
        # на скрине выключены (как кнопка LONG/SHORT на карте) — направление в публичном посте не показываем
        try:
            await pg.evaluate("(()=>{try{S.div=false;const b=document.getElementById('dvb');if(b)b.className='';if(typeof draw==='function')draw();}catch(e){}if(S.tf!=='1d'&&typeof setTf==='function')setTf('1d');})()")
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
  /* 15.12 (Shinobi_Di: цена колебалась у сигнала, в Telegram летело «лонг, лонг, лонг»): сигналы считаем ТОЛЬКО на последней
     ЗАКРЫТОЙ свече робота (DATA.day), как sigBox на странице, а не на живой незакрытой свече — там сигнал то появляется, то пропадает */
  try{if(R&&R.length>60){const N=R.length,T=R.map(r=>r.t),old=ETFSEL['1d'];ETFSEL['1d']=[10,30];const ef=etfSeries(T,N,'1d');let X=etfCross(ef,N,3);ETFSEL['1d']=old;
    const iso=t=>new Date(t).toISOString().slice(0,10);let K=-1;for(let i=N-1;i>=0;i--)if(iso(R[i].t)===d){K=i;break;}
    if(K>=0){const EL=etfLongSet(R,X,'1d');if(EL.L.some(x=>x.k===K&&!x.bl))sig.push(['C★ LONG',1]);
    if(divFind(R,macdOf(R.map(r=>r.c)).m,3).some(x=>x.dir<0&&x.i===K))sig.push(['C★ SHORT',-1]);
    if(capShort(R).L.includes(K))sig.push(['E★ SHORT',-1]);if(capLong(R).L.includes(K))sig.push(['E★ LONG',1]);}}}catch(e){}
  (DATA.sig_pf||[]).forEach(([sd,lb,dr])=>{if(sd===d)sig.push([lb,dr]);});   /* 13.12: ★ T3 и O — часть фаворита */
  sig=sig.map(([n,side])=>{let r=null;try{r=recommend(side)}catch(e){}return {n,side,st:r&&r.st,tk:r&&r.tk,rr:r&&r.rr};});
  const pos=(P,n)=>P&&P.open?{n,dir:P.open.dir,e:P.open.e,stop:P.open.stop,d:P.open.d}:{n};
  const nx=new Date(Date.parse(d+'T00:00:00Z')+864e5).toISOString().slice(0,10),nx2=new Date(Date.parse(d+'T00:00:00Z')+2*864e5).toISOString().slice(0,10);
  const ev=(DATA.cal||[]).filter(x=>(x.imp||0)>=3&&(x.d===nx||x.d===nx2)).map(x=>x.d.slice(8,10)+'.'+x.d.slice(5,7)+' '+x.e);
  /* 15.12 (Shinobi_Di: пост ушёл со «сделка открыта», а стоп уже выбило): статус позиций берём с сайта — kaiSimPF считает
     стоп по минимуму/максимуму, срок по закрытию и вход по закрытию по свечам ПОСЛЕ сверки робота. Свечи — из страницы, а если
     биржа недоступна с сервера GitHub — из data/btc_daily.csv робота (window.__DAILY). */
  let evs=[],ent=[];try{const DY=window.__DAILY||[];if(!S.daily||!S.daily.length)S.daily=DY;else{const last=S.daily[S.daily.length-1].t;S.daily=S.daily.concat(DY.filter(r=>r.t>last));}
    if(DATA.paper_pf){kaiSimPF(DATA.paper_pf);evs=(S.kaiHit||[]).map(x=>({n:x.n,how:x.how,x:Math.round(x.x),u:Math.round(x.u*100)/100,day:x.dk,dir:x.o.dir,d:x.o.d,e:x.o.e}));ent=(S.kaiEnt||[]).map(x=>({n:x.n,dir:x.dir,d:x.d,day:x.day,x:Math.round(x.x)}));}}catch(e){}
  let lp=null;try{if(S.lp&&S.lp.p&&Date.now()-S.lp.t<10*60e3)lp=Math.round(S.lp.p)}catch(e){}  /* 23.12: живая цена страницы — медиана бирж, не старше 10 минут */
  return {lp,evs,ent,bal:(DATA.paper_pf||{}).bal,d,c:Math.round(L[3]),ch:(L[3]/P[3]-1)*100,pos:(DATA.paper_pf?[...(DATA.paper_pf.open_all||[]),...(DATA.paper_pf.pending||[])].map(o=>({n:o.src,dir:o.dir,e:o.e,stop:o.stop,d:o.d})):[pos(DATA.paper_c,'C'),pos(DATA.paper_e,'E')]),sig,ev,nx};})()"""
info = asyncio.run(shots())
DF='.tgd/day'
# сигнал шлём В МОМЕНТ ПОЯВЛЕНИЯ: если дневной пост уже ушёл, а позже (данные ETF пришли позже) появился новый ★ —
# отдельное срочное сообщение со скрином. Каждый сигнал — один раз (.tgd/sigs).
SG='.tgd/sigs'; SENT=set(open(SG).read().split('\n')) if os.path.exists(SG) else set()
NEW=[x for x in info['sig'] if info['d']+':'+x['n'] not in SENT]
# 15.12: события позиций фаворита (стоп, срок, вход) — отдельным срочным сообщением, каждое один раз (.tgd/evs)
EVF='.tgd/evs'; EVS=set(open(EVF).read().split('\n')) if os.path.exists(EVF) else set()
EVK=lambda x:f"{x['n']}:{x['d']}:{x.get('how','вход')}"
EVALL=info.get('evs',[])+[dict(x,how='вход') for x in info.get('ent',[])]
NEWEV=[x for x in EVALL if EVK(x) not in EVS]
DONE=os.path.exists(DF) and open(DF).read().strip()==info['d']
FORCE=os.environ.get('FORCE','')=='1'
# 17.12.2026 (Shinobi_Di: «три раза в день новости и итог, итог в третьем вечернем, к сообщениям скрин и кнопку; спам исключить»):
# плановые посты — ТОЛЬКО в три окна по Гааге: утро 08:30, обед 13:00, вечер 21:40 (итог дня Kairos пишет в 21:38; ждём его до 23:00).
# Каждое окно — один раз за день (.tgd/slots, хранится в ветке tg-state). Ночью плановых постов нет. Срочные (новый ★, стоп/срок/вход)
# — как раньше, сразу и по одному разу. Предохранитель: не больше 13 сообщений бота за сутки (3 выпуска × 3: график, текст, голосовое + срочные).
import datetime as _dts
from zoneinfo import ZoneInfo as _ZIs
_NH=_dts.datetime.now(_ZIs('Europe/Amsterdam'));_hm=_NH.strftime('%H:%M');TODAY=_NH.strftime('%Y-%m-%d')
SLOT='утро' if '08:30'<=_hm<'13:00' else 'обед' if '13:00'<=_hm<'21:40' else 'вечер' if _hm>='21:40' else None
if os.environ.get('VOICE_TEST','')=='1' and os.environ.get('TEST_SLOT'):SLOT=os.environ['TEST_SLOT']   # 23.12: проба голосового в любое время (в чат ничего не уходит)
SLF='.tgd/slots';SLS=set(open(SLF).read().split('\n')) if os.path.exists(SLF) else set()
try:DG=json.load(open('data/news_verified.json')).get('digest') or {}
except Exception:DG={}
DGOK=DG.get('id')==TODAY and bool(DG.get('lines'))
WAIT=SLOT=='вечер' and not DGOK and _hm<'23:00'
CNF='.tgd/count';CNT=dict(x.split('=') for x in open(CNF).read().split() if '=' in x) if os.path.exists(CNF) else {}
NSENT=int(CNT.get(TODAY,0))
DONE=(SLOT is None or f'{TODAY}:{SLOT}' in SLS or WAIT)
print('окно:',SLOT or 'ночь — плановых постов нет','| уже было:',f'{TODAY}:{SLOT}' in SLS,'| ждём итог дня:',WAIT,'| сообщений сегодня:',NSENT)
if NSENT>=13 and not FORCE:print('ПРЕДОХРАНИТЕЛЬ: 13 сообщений за сутки — больше не шлю');sys.exit(0)
if DONE and not NEW and not NEWEV and not FORCE:
    print('окно', SLOT, 'уже отправлено или не время, новых сигналов и событий нет — пропускаю'); sys.exit(0)
ALERT=DONE and NEW and not FORCE
EVONLY=DONE and NEWEV and not NEW and not FORCE
if os.environ.get('MARK_ONLY','')=='1':   # служебно: отметить день и сигналы как отправленные, ничего не слать
    os.makedirs('.tgd',exist_ok=True);open(DF,'w').write(info['d']);open(SG,'w').write('\n'.join(SENT|{info['d']+':'+x['n'] for x in info['sig']}))
    open(EVF,'w').write('\n'.join(EVS|{EVK(x) for x in EVALL}))
    if SLOT:open(SLF,'w').write('\n'.join(SLS|{f'{TODAY}:{SLOT}'}))
    print('отмечено без отправки:',info['d'],SLOT);sys.exit(0)
if ALERT: info['sig']=NEW
import html as H
WHY={'C★ LONG': 'потоки ETF 10/30 пересеклись вверх — фонды снова покупают', 'C★ SHORT': 'выдох↓: цена обновила максимум, а MACD нет — покупатели выдыхаются', 'E★ SHORT': 'капитуляция: приток в ETF (EMA20) упал в нижние 10% истории — фонды сливают', 'E★ LONG': 'фандинг за 7 дней ниже нуля — шорты перегружены, их начинают выносить', 'T3★ LONG': 'тренд: пробой 20-дн. максимума + MACD растёт, цена выше 200-дн. средней', 'T3★ SHORT': 'тренд: пробой 20-дн. минимума + MACD падает, медвежий режим', 'O★ SHORT': 'рост на плечах: цена +5% и открытый интерес +5% за 7 дней'}
f=lambda v:'$'+format(int(round(v)),',').replace(',',' ')
dd=lambda x:x[8:10]+'.'+x[5:7]
import datetime as _dtz
try:
    from zoneinfo import ZoneInfo as _ZI;NOW=_dtz.datetime.now(_ZI('Europe/Amsterdam')).strftime('%d.%m %H:%M')
except Exception:NOW=_dtz.datetime.utcnow().strftime('%d.%m %H:%M UTC')
EVBY={x['n']:x for x in info.get('evs',[])}
# 22.12 (Shinobi_Di: «из сигналов лонг шорт в публичных постах надо убрать, заменить: робот увидел, принял решение, для обучения»):
# в постах нет направления, цен входа, стопов и тейков — только журнал учебного робота: увидел сигнал, принял решение, итог.
import re as _re
nm=lambda n:_re.sub(r'\s*★?\s*(LONG|SHORT)\b','',str(n or '')).replace('★','').strip() or 'система'
def etxt(x):   # событие учебной сделки одной строкой
    if x['how']=='вход':return f"✅ <b>{nm(x['n'])}</b>: робот увидел сигнал и открыл учебную сделку на закрытии {dd(x['day'])}"
    s='+' if x['u']>=0 else '−'
    return (f"⛔ <b>{nm(x['n'])}</b>: учебная сделка закрыта по стопу ({dd(x['day'])}) · {s}${abs(x['u']):.0f} к демо-счёту" if x['how']=='стоп' else
            f"⏱ <b>{nm(x['n'])}</b>: учебная сделка закрыта по сроку ({dd(x['day'])}) · {s}${abs(x['u']):.0f} к демо-счёту")
def ptxt(q):
    if q.get('n') in EVBY:return etxt(EVBY[q['n']])
    if not q.get('dir'):return f"{nm(q['n'])}: вне рынка"
    return f"{nm(q['n'])}: робот в учебной сделке с {dd(q['d'])}" if q.get('e') else f"{nm(q['n'])}: робот открывает учебную сделку на закрытии"

SLN={'утро':'☀️ утро','обед':'🕐 обед','вечер':'🌙 вечер'}.get(SLOT,'')
# 23.12 (Shinobi_Di: «в сообщении цена и живая цена различаются на момент выхода новостей»): первой строкой — живая цена
# (та же, что на карте), ниже — закрытие дня, по которому решает робот. Нет живой цены — как раньше, только закрытие.
_PX=([f"<b>{f(info['lp'])}</b> — цена сейчас, {NOW[-5:]} по Гааге","",
      f"<i>закрытие дня {dd(info['d'])}: {f(info['c'])} ({info['ch']:+.1f}%) — по нему решения робота; позиции — на {NOW}</i>"] if info.get('lp') else
     [f"<b>{f(info['c'])}</b>  ({info['ch']:+.1f}% за день)","",f"<i>цена и решения робота — по закрытию {dd(info['d'])}; позиции — на {NOW} по Гааге</i>"])
L=[f"🟠 <b>KAIROS · BTC · {SLN}</b>  {NOW}"]+_PX+["",
   "🤖 <b>Робот Kairos</b> — учебный демо-счёт (системы C+E+T3+O)"]+([ptxt(q) for q in info['pos']] or ["все системы вне рынка"])
if info['sig']:
    L+=["","🤖 <b>РОБОТ ПРИНЯЛ РЕШЕНИЕ</b> — учебная сделка на демо-счёте, на закрытии "+dd(info['nx'])]
    if any(e.startswith(dd(info['nx'])) for e in info['ev']):L.append("⛔ <b>Это день события (ФРС/CPI/NFP/PCE/Банк Японии) — по своему правилу робот пропускает</b>")
    L.append("Система: "+', '.join(sorted({nm(x['n']) for x in info['sig']}))+". Почему так решил и чем кончилось — разбор после закрытия сделки.")
else:
    L+=["","🤖 Новых решений у робота нет — ждёт."]
if info['ev']:L+=["","⛔ <b>Робот не входит:</b> "+'; '.join(H.escape(e) for e in info['ev'])]
if EVONLY:  # 15.12: срочное о позиции — только событие, без сводки и графика
    _b=(info.get('bal') or 1000)+sum(x.get('u',0) for x in info.get('evs',[]))
    L=[f"🔔 <b>KAIROS · УЧЕБНАЯ СДЕЛКА</b>  {NOW} по Гааге",""]+[etxt(x) for x in NEWEV]+["",f"Демо-баланс робота ≈ <b>{f(_b)}</b> (робот подтвердит запись при сверке)"]
if ALERT:  # срочное: только сигнал (причина, стоп, тейк, события), без сводки и новостей
    k=next(i for i,l in enumerate(L) if 'ПРИНЯЛ РЕШЕНИЕ' in l)
    L=[f"🤖 <b>KAIROS · РЕШЕНИЕ РОБОТА</b>  {dd(info['d'])}.{info['d'][:4]} · {f(info['c'])}",""]+L[k:]
try:
    if ALERT or EVONLY: raise StopIteration
    # 17.12: новости окна — всё, что робот положил в ленту (data/news_tg.json, она же лента сайта) после прошлого окна
    LTF='.tgd/slot_t';_last=open(LTF).read().strip() if os.path.exists(LTF) else (_dts.datetime.utcnow()-_dts.timedelta(hours=12)).strftime('%Y-%m-%d %H:%M')
    try:FD=json.load(open('data/news_tg.json'))
    except Exception:FD=[]
    N=[e for e in FD if str(e.get('add') or e.get('t',''))>_last][:8]   # 26.12: по времени попадания в ленту ('add'), не статьи
    TAG={'проверено_Kairos':'✅','подтверждено_СМИ':'☑️','не_проверено':'⚪'}
    if N:
        L+=["",f"📰 <b>Новости с прошлого выпуска</b> ({len(N)})"]
        for n in N:
            s0=(n.get('src') or [['','']])[0]
            L.append(f"{TAG.get(n.get('tag'),'•')} {H.escape(n.get('title',''))} — <a href=\"{H.escape(s0[1] if len(s0)>1 else '')}\">{H.escape(s0[0])}</a>")
        L.append("<i>✅ проверено Kairos · ☑️ совпадает в 2+ изданиях · ⚪ пока один источник</i>")
    else:   # 26.12.2026: вместо голого «нет» — с какого времени ленты молчат и какой источник похож на заглохший (tools/news_note.py)
        try:
            from news_note import quiet as _nq;L+=[""]+_nq(_last)
        except Exception as _e:print('новости, пояснение:',_e);L+=["","📰 Новых новостей с прошлого выпуска нет."]
    # 17.12: отпечатки дельты (наблюдение, не сигнал) — новые с прошлого выпуска и те, что ещё идут
    try:
        PR=(json.load(open('build/data.json')).get('prints') or {}).get('items',[])
        _lp=_last.replace(' ','T')[:13]
        PN=[z for z in PR if z['t']>=_lp or z.get('status')=='идёт']
        if PN:
            L+=["","🔎 <b>Отпечатки дельты 4Ч</b> <i>(наблюдение, не сигнал)</i>"]
            for z in PN[-4:]:
                g=z['side']=='покупатель'
                L.append(f"{'🟢' if g else '🔴'} {z['side']} · {dd(z['t'][:10])} {z['t'][11:13]}:00 UTC · всплески {' → '.join(('+' if v>0 else '')+str(v) for _,v in z['spikes'])} $M"
                         +(f" · ср. цена {f(z['avg'])}" if z.get('avg') else ''))   # 22.12: без входа/стопа/цели — это не сигнал
    except Exception as e:print('отпечатки:',e)
    # 17.12: 🧩 совокупность факторов (наблюдение, не фильтр) — одна строка в каждом выпуске
    try:
        CN=(json.load(open('build/data.json')).get('conf') or {}).get('now') or {}
        if CN:
            w={1:'▲ попутный',-1:'▼ встречный'}.get(CN.get('wind'),'нейтральный');e=CN.get('etf5')
            es='нет данных' if e is None else f"{'+' if e>0 else '−'}${abs(round(e))} млн"
            pz=CN.get('print');ps='нет' if not pz else (('▲ скрыт. покупатель' if pz['side']=='покупатель' else '▼ скрыт. продавец')+(f" · ср. ${round(pz['avg']):,}" if pz.get('avg') else ''))
            ss=('робот принял решение ('+', '.join(sorted({str(x.get('src')) for x in CN.get('stars')}))+')') if CN.get('stars') else 'у робота решений нет'
            cy=CN.get('cycle') or {};cs=(f" · цикл {'▲ дешевеют' if cy.get('dir',0)>0 else '▼ дорожают'} с {cy['from'][8:10]}.{cy['from'][5:7]}"+{1:', выше 0',-1:', ниже 0'}.get(CN.get('zone'),'')) if cy.get('from') else ''
            L+=["",f"🧩 <b>Совокупность</b>{cs}: ветер {w} · ETF 5 дн {es} · отпечаток 4Ч: {ps} · сигнал: {ss}"+(f" · наклонные: {CN['tl']}" if CN.get('tl') else "")+(f" · блоки: {CN['rng']}" if CN.get('rng') else "")+" <i>(наблюдение, не фильтр)</i>"]
    except Exception as e:print('совокупность:',e)
    # 27.12.2026 ВЗГЛЯД KAIROS (Shinobi_Di: «данные есть — 4Ч, гипотезы, макро, — а пользоваться ими в совокупности не научились;
    # при каждом анализе 3 раза в день, за день и за неделю сводить всё, чтобы понимать, насколько ошиблись и куда идём»).
    # Перед выпуском Kairos сводит все данные (docs/README_KAIROS.md → «Взгляд Kairos») и пишет data/views.json; build/views.py
    # сверяет вывод с ценой через 24 ч. Утром и в обед — блок до итога, вечером — после итога дня. По воскресеньям вечером — неделя.
    def _view():
        try:
            VW=json.load(open('data/views.json'));VI=(VW.get('items') or [None])[0];VS=(json.load(open('build/data.json')).get('views') or {});R=[]
            if VI and VI.get('id')==f'{TODAY}-{SLOT}' and VI.get('lines'):
                P=VI.get('p') or {};ps=f"▲ {P.get('up',0)}% · ↔ {P.get('flat',0)}% · ▼ {P.get('down',0)}%" if P else {1:'▲ вверх',-1:'▼ вниз',0:'↔ боковик'}.get(VI.get('call'),'?')
                R+=["",f"🧭 <b>Взгляд Kairos</b> · на сутки: {ps}"]+[H.escape(x) for x in VI['lines'][:6]]
                sk=(f", навык против простых частот {VS['bss']:+.2f}" if VS.get('bss') is not None else '')
                R.append(f"<i>Журнал взглядов: угадано {VS['hit']} из {VS['n']}{sk} (сверка через 24 ч, ▲/▼ — ход больше 1%). Это взгляд, не сигнал: робот входит только по ★.</i>" if VS.get('n') else "<i>Это взгляд, не сигнал: робот входит только по ★. Каждый взгляд сверяется с ценой через 24 ч.</i>")
            WK=VW.get('weekly') or {}
            if SLOT=='вечер' and _NH.weekday()==6 and WK.get('id')==_NH.strftime('%G-W%V') and WK.get('lines'):
                R+=["",f"📅 <b>Неделя Kairos</b>  {H.escape(WK.get('when',''))}"]+[H.escape(x) for x in WK['lines'][:8]]
            MN=VW.get('monthly') or {};_pm=(_NH.replace(day=1)-_dts.timedelta(days=1)).strftime('%Y-%m')   # 27.12: «Месяц Kairos» — вечером 1-го числа
            if SLOT=='вечер' and _NH.day==1 and MN.get('id')==_pm and MN.get('lines'):
                R+=["",f"🗓 <b>Месяц Kairos</b>  {H.escape(MN.get('when',''))}"]+[H.escape(x) for x in MN['lines'][:10]]
            return R
        except Exception as e:print('взгляд:',e);return []
    if SLOT!='вечер':L+=_view()
    if SLOT=='вечер':
        if DGOK:L+=["",f"🧭 <b>Итог дня</b>  {H.escape(DG.get('when',''))}"]+[H.escape(x) for x in DG['lines']]
        else:L+=["","🧭 Итог дня сегодня не готов — Kairos допишет его в утреннем выпуске."]
        L+=_view()
except StopIteration: pass
except Exception as e:print('новости:',e)
L+=["","<i>🥷 Shinobi_Di — школа дисциплины трейдера: сначала дисциплина, потом результат. 🤖 Учебный робот на демо-счёте: журнал его решений, а не рекомендация и не сигнал к сделке.</i> Карта: shinobi-ai.github.io/btc-data"]   # 27.12 (245): нить проекта
text='\n'.join(L)
# 31.12 (314): голос — общая картина, подробные цифры — на сайте, вкладка «Новости»
# 28.12.2026 (Shinobi_Di: «не так много писать — увидев большое сообщение, вряд ли будут читать; кратко писать, а раскрыто рассказывать»):
# плановый выпуск в тексте — коротко (цена, робот, 3 главные новости, строка взгляда/итога), всё подробно — в голосовом.
# Голос строится из полного L (tg_voice.speech), текст — из краткого. Срочные (ALERT/EVONLY) и так короткие — не трогаем.
def _short(L):
    B=[];cur=[]
    for x in L:
        if x=='':
            if cur:B.append(cur)
            cur=[]
        else:cur.append(x)
    if cur:B.append(cur)
    out=[];nn=0
    for b in B:
        h=b[0]
        if h.startswith('📰'):
            news=[x for x in b[1:] if not x.startswith('<i>')];nn=len(news)
            out.append([h]+news[:3]+([f"<i>…и ещё {len(news)-3} — на сайте, в разделе «Новости»</i>"] if len(news)>3 else []))
        elif h.startswith('🔎') or h.startswith('🧩'):continue                       # отпечатки и совокупность — только голосом
        elif h.startswith('🧭') or h.startswith('📅') or h.startswith('🗓'):out.append(b[:2] if 'Итог дня' in h else b[:1])
        elif h.startswith('<i>🥷'):out.append(["🔊 <b>Общая картина и вывод — в голосовом Kairos.</b> <i>Учебный робот на демо-счёте: журнал решений, не рекомендация.</i> Карта: shinobi-ai.github.io/btc-data"])
        else:out.append(b)
    return '\n\n'.join('\n'.join(b) for b in out)
if SLOT and not ALERT and not EVONLY:
    _full=text;text=_short(L);print(f'выпуск: кратко {len(text)} зн (полный {len(_full)} — в голос)')
# 23.12 (Shinobi_Di: «давай голосовой, это не надо никуда переходить… пусть приходит на 10 минут позже, но зато придёт вместе»):
# ПЛАНОВЫЙ выпуск с голосом — здесь только готовим .tgv/ (текст, график, текст для голоса, итоговая отметка «уже отправлено»)
# и ничего не шлём; голос Kairos считают задачи say в tg.yml, а график + текст + голосовое отправляет задача send (tools/tg_voice.py).
# Срочные (новый ★, стоп/срок/вход) — сразу, без голоса.
if os.environ.get('VOICE_PREP','')=='1' and SLOT and not ALERT and not EVONLY and os.environ.get('PHOTO_ONLY','')!='1':
    import tg_voice,shutil
    _cut=(_NH-_dts.timedelta(days=7)).strftime('%Y-%m-%d');CNT2=dict(CNT);CNT2[TODAY]=str(NSENT+3)
    _st={'day':info['d'],'slots':'\n'.join(sorted(x for x in SLS|{f'{TODAY}:{SLOT}'} if x[:10]>=_cut)),
         'slot_t':_dts.datetime.utcnow().strftime('%Y-%m-%d %H:%M'),'count':' '.join(f'{k}={v}' for k,v in CNT2.items() if k>=_cut),
         'sigs':'\n'.join(SENT|{info['d']+':'+x['n'] for x in info['sig']}),'evs':'\n'.join(EVS|{EVK(x) for x in EVALL})}
    _it=tg_voice.speech(L,SLOT,NOW,info);_ch=tg_voice.chunks(_it)
    os.makedirs('.tgv',exist_ok=True);shutil.copy('shot_chart.png','.tgv/shot_chart.png')
    json.dump({'text':text,'kb':KB,'caption':f"BTC · {SLN} · {NOW}",'slot':SLOT,'today':TODAY,'state':_st,'items':_it,'chunks':_ch},open('.tgv/rel.json','w'),ensure_ascii=False)
    with open(os.environ.get('GITHUB_OUTPUT','/dev/null'),'a') as _g:_g.write(f"voice=yes\nchunks={json.dumps(list(range(len(_ch))))}\n")
    print('выпуск с голосом подготовлен:',SLOT,'| кусков голоса:',len(_ch),'| знаков:',sum(map(len,_it)));sys.exit(0)
import subprocess
out='{"ok":true} (без графика: срочное о позиции)' if EVONLY else subprocess.run(['curl','-s','-F',f'chat_id={chat}','-F','photo=@shot_chart.png','--form-string','reply_markup='+KB,'--form-string',f"caption=BTC · {SLN or 'сигнал'} · {NOW}",API+'sendPhoto'],capture_output=True,text=True).stdout
print('график', 'ok' if '"ok":true' in out else out[:300])
if os.environ.get('PHOTO_ONLY','')=='1':   # 13.12: только скрин с кнопкой (ручной запуск), без текста и новостей; день не отмечаем
    sys.exit(0)
import tg_voice;r=tg_voice.send_text(call,chat,text,KB)   # 28.12: кусками до 4096 знаков (лимит Telegram), как в выпуске с голосом
os.makedirs('.tgd',exist_ok=True);open(DF,'w').write(info['d'])
if not ALERT and not EVONLY and SLOT:
    open(SLF,'w').write('\n'.join(sorted(x for x in SLS|{f'{TODAY}:{SLOT}'} if x[:10]>=(_NH-_dts.timedelta(days=7)).strftime('%Y-%m-%d'))))
    open('.tgd/slot_t','w').write(_dts.datetime.utcnow().strftime('%Y-%m-%d %H:%M'))
CNT[TODAY]=str(NSENT+(1 if EVONLY else 2));open(CNF,'w').write(' '.join(f'{k}={v}' for k,v in CNT.items() if k>=(_NH-_dts.timedelta(days=7)).strftime('%Y-%m-%d')))
open(SG,'w').write('\n'.join(SENT|{info['d']+':'+x['n'] for x in info['sig']}))
open(EVF,'w').write('\n'.join(EVS|{EVK(x) for x in EVALL}))   # 15.12: события, вошедшие в пост или срочное, — отправлены
