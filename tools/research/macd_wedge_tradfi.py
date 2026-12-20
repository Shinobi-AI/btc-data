"""Гипотеза №18 на традиционных рынках (песочница; на сайт ничего — решение Shinobi_Di 20.12).
Shinobi_Di: клин сработал на индексе доллара (август 2026, 96–97), «на фондовом рынке, наверное, работает лучше».
Shinobi_Di 19:57: проверять на 4Ч, не на часовом.
Записано ДО прогона (коммит с этим файлом — метка времени):
- правило клина — macd_wedge.py без единой правки;
- DXY 4Ч: Yahoo даёт часовые только за 2 года, поэтому DXY собираем по официальной формуле ICE из шести валютных пар
  (EURUSD, USDJPY, GBPUSD, USDCAD, USDSEK, USDCHF), часовые свечи Dukascopy с 2004 года → свечи 4Ч по UTC;
- главный замер 1: DXY 4Ч, лонг, доход через 120 свечей 4Ч (~месяц торгов) против случайных свечей DXY (2000 повторов);
- главный замер 2: шесть валютных пар 4Ч вместе, лонг, 120 свечей, база — случайные свечи той же пары;
- два главных замера → порог p < 0,025 у каждого. Иначе — не подтверждено;
- справочно: зеркальный шорт, 30 свечей; дневки с 1990 (Yahoo/Stooq): DXY, S&P 500, Nasdaq 100, Dow, золото, EURUSD, USDJPY, GBPUSD;
  сигналы DXY 4Ч в 2026 году (сделка Shinobi_Di в августе).
ПОПРАВКА ДО ПРОГОНА (20.12 ~20:45, данных ещё не видели): с GitHub Dukascopy отвечает 503, Stooq — страницей вместо данных,
Yahoo с period1 — 429; работает Yahoo query2 с range. Поэтому: 4Ч — из часовых Yahoo, только последние 2 года (дальше Yahoo не даёт),
это мало для статистики → 4Ч справочно (видит ли правило сделку Shinobi_Di по DXY в августе 2026);
главные замеры: DXY дневка с 1990, лонг, 30 дней (p<0,025) и все 8 рынков вместе, дневка, лонг, 30 дней (p<0,025).
Нужен интернет → запуск через research.yml."""
import os,sys,json,time,random,urllib.request,csv,io,lzma,struct,calendar,math
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(__file__))
sys.stdout.reconfigure(line_buffering=True)   # лог виден, даже если шаг оборвётся
START=time.time()
from macd_wedge import events,ROOT
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
MARKETS=[('DXY','DX-Y.NYB','dx.f'),('S&P 500','^GSPC','^spx'),('Nasdaq 100','^NDX','^ndx'),('Dow','^DJI','^dji'),
         ('Золото','GC=F','xauusd'),('EURUSD','EURUSD=X','eurusd'),('USDJPY','JPY=X','usdjpy'),('GBPUSD','GBPUSD=X','gbpusd')]
P1=int(time.mktime((1990,1,1,0,0,0,0,0,0)))

def get(url):
    for k in range(2):
        if time.time()-START>1500:print('  бюджет времени исчерпан, пропуск',url[:70]);return None
        t=time.time()
        try:return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=15).read()
        except Exception as e:print('  повтор',url[:70],e,f'{time.time()-t:.0f}с');time.sleep(5)
    return None

def yahoo(sym,interval='1d',rng='max'):
    time.sleep(3)
    raw=get(f'https://query2.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?range={rng}&interval={interval}&includePrePost=false')
    if not raw:return None
    try:
        r=json.loads(raw)['chart']['result'][0];ts=r['timestamp'];cl=r['indicators']['quote'][0]['close']
    except Exception as e:print('  yahoo разбор',e);return None
    fmt='%Y-%m-%d' if interval=='1d' else '%Y-%m-%dT%H'
    out=[(time.strftime(fmt,time.gmtime(t)),c) for t,c in zip(ts,cl) if c is not None]
    if interval=='1d':out=[x for x in out if x[0]>='1990-01-01'][:-1]                      # последний день может быть незакрытым
    return out

def stooq(sym):
    raw=get(f'https://stooq.com/q/d/l/?s={sym}&i=d')
    if not raw or b'Date' not in raw[:50]:return None
    R=list(csv.DictReader(io.StringIO(raw.decode())))
    return [(r['Date'],float(r['Close'])) for r in R if r['Date']>='1990-01-01' and r.get('Close')][:-1]

def test(T,C,H):
    out={};N=len(C)
    for side,lab in ((1,'long'),(-1,'short')):
        ev,_,_=events(C,side);pool=[side*(C[i+H]/C[i]-1) for i in range(36,N-H)]
        rows=[side*(C[e[0]+H]/C[e[0]]-1) for e in ev if e[0]+H<N]
        out[lab]={'events':[[T[e[0]],round(C[e[0]],4)] for e in ev],'rows':rows,'pool':pool}
    return out

def pval(rows,pools):
    m=sum(rows)/len(rows);random.seed(18)
    cnt=sum(1 for _ in range(2000) if sum(random.choice(p) for p in pools)/len(rows)>=m)
    return cnt/2000

res={'rule':'macd_wedge.py без правок','markets':{}}
pooled={1:([],[]),-1:([],[])}
for name,ysym,ssym in MARKETS:
    d=yahoo(ysym);src='Yahoo'
    if not d or len(d)<500:d=stooq(ssym);src='Stooq'
    if not d or len(d)<500:print(f'\n=== {name}: данных нет');res['markets'][name]={'error':'нет данных'};continue
    T=[x[0] for x in d];C=[x[1] for x in d];M0=None
    print(f'\n=== {name} ({src}): {len(C)} дней ({T[0]} … {T[-1]})')
    M={'src':src,'from':T[0],'to':T[-1],'bars':len(C)}
    for H in (7,14,30):
        r=test(T,C,H)
        for side,lab in ((1,'long'),(-1,'short')):
            rows,pool=r[lab]['rows'],r[lab]['pool']
            if H==30:
                pooled[side][0].extend(rows);pooled[side][1].extend([pool]*len(rows))
                M[lab+'_events']=r[lab]['events']
            if rows:
                m=sum(rows)/len(rows);b=sum(pool)/len(pool);p=pval(rows,[pool]*len(rows))
                M[f'{lab}_{H}']={'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(sum(1 for x in rows if x>0)/len(rows),3),'p':p}
                print(f'  {"лонг" if side>0 else "шорт"} {H:>2} дн.: n={len(rows)}, в сторону сделки {m*100:+.2f}% (база {b*100:+.2f}%), прибыльных {M[f"{lab}_{H}"]["win"]*100:.0f}%, p={p:.3f}')
            else:print(f'  {"лонг" if side>0 else "шорт"} {H:>2} дн.: сигналов нет')
    res['markets'][name]=M
    print('  сигналы лонг:',[e[0] for e in M.get('long_events',[])][-12:])
print('\n=== ИТОГ')
for side,lab in ((1,'long'),(-1,'short')):
    rows,pools=pooled[side]
    if rows:
        m=sum(rows)/len(rows);b=sum(sum(p)/len(p) for p in pools)/len(rows);p=pval(rows,pools)
        res['pooled_'+lab]={'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(sum(1 for x in rows if x>0)/len(rows),3),'p':p}
        print(f'все рынки, {"лонг" if side>0 else "шорт"} 30 дн.: n={len(rows)}, {m*100:+.2f}% (база {b*100:+.2f}%), прибыльных {res["pooled_"+lab]["win"]*100:.0f}%, p={p:.3f}')
dx=res['markets'].get('DXY',{}).get('long_30');pl=res.get('pooled_long')
res['verdict_dxy_daily']='подтверждено' if dx and dx['mean']>dx['base'] and dx['p']<0.025 else ('нет данных' if not dx else 'не подтверждено')
res['verdict_pooled_daily']='подтверждено' if pl and pl['mean']>pl['base'] and pl['p']<0.025 else 'не подтверждено'
print('ВЕРДИКТ (главное, дневки): DXY —',res['verdict_dxy_daily'],'| 8 рынков вместе —',res['verdict_pooled_daily'])
# ===== СПРАВОЧНО: 4Ч за последние 2 года (часовые Yahoo → 4Ч по UTC) =====
res['h4']={};st={1:([],[]),-1:([],[])}
for name,ysym,_ in MARKETS:
    h=yahoo(ysym,'60m','730d')
    if not h or len(h)<500:print(f'4Ч {name}: нет данных');continue
    import calendar as _c
    b4={}
    for t,c in h:b4[_c.timegm(time.strptime(t,'%Y-%m-%dT%H'))//14400]=c
    ks=sorted(b4);T=[time.strftime('%Y-%m-%dT%H',time.gmtime(k*14400)) for k in ks];C=[b4[k] for k in ks]
    o={'bars':len(C),'from':T[0],'to':T[-1]}
    for H in (30,120):
        r=test(T,C,H)
        for side,lab in ((1,'long'),(-1,'short')):
            rows,pool=r[lab]['rows'],r[lab]['pool']
            o[f'{lab}_events']=r[lab]['events']
            if rows:
                m=sum(rows)/len(rows);bb=sum(pool)/len(pool);o[f'{lab}_{H}']={'n':len(rows),'mean':round(m,4),'base':round(bb,4)}
                if H==30:st[side][0].extend(rows);st[side][1].extend([pool]*len(rows))
    res['h4'][name]=o
    print(f'4Ч {name}: {len(C)} свечей ({T[0]} … {T[-1]}) | лонг-сигналы: {[e[0] for e in o["long_events"]]} | шорт: {[e[0] for e in o["short_events"]]}')
    for k in ('long_30','short_30','long_120','short_120'):
        if k in o:print(f'   {k}: n={o[k]["n"]}, {o[k]["mean"]*100:+.2f}% (база {o[k]["base"]*100:+.2f}%)')
for side,lab in ((1,'long'),(-1,'short')):
    rows,pools=st[side]
    if rows:
        m=sum(rows)/len(rows);bb=sum(sum(p)/len(p) for p in pools)/len(rows);p=pval(rows,pools)
        res['h4_pooled_'+lab]={'n':len(rows),'mean':round(m,4),'base':round(bb,4),'win':round(sum(1 for x in rows if x>0)/len(rows),3),'p':p}
        print(f'4Ч, 8 рынков за 2 года вместе, {"лонг" if side>0 else "шорт"} 30 св.: n={len(rows)}, {m*100:+.2f}% (база {bb*100:+.2f}%), прибыльных {res["h4_pooled_"+lab]["win"]*100:.0f}%, p={p:.3f}')
json.dump(res,open(ROOT+'/data/research/macd_wedge_tradfi.json','w'),ensure_ascii=False,indent=1)
