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
Нужен интернет → запуск через research.yml."""
import os,sys,json,time,random,urllib.request,csv,io,lzma,struct,calendar,math
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.dirname(__file__))
from macd_wedge import events,ROOT
UA={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
MARKETS=[('DXY','DX-Y.NYB','dx.f'),('S&P 500','^GSPC','^spx'),('Nasdaq 100','^NDX','^ndx'),('Dow','^DJI','^dji'),
         ('Золото','GC=F','xauusd'),('EURUSD','EURUSD=X','eurusd'),('USDJPY','JPY=X','usdjpy'),('GBPUSD','GBPUSD=X','gbpusd')]
P1=int(time.mktime((1990,1,1,0,0,0,0,0,0)))

def get(url):
    for k in range(4):
        try:return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=40).read()
        except Exception as e:print('  повтор',url[:70],e);time.sleep(4+k*4)
    return None

def yahoo(sym,interval='1d',p1=P1):
    raw=get(f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?period1={p1}&period2={int(time.time())}&interval={interval}&includePrePost=false')
    if not raw:return None
    try:
        r=json.loads(raw)['chart']['result'][0];ts=r['timestamp'];cl=r['indicators']['quote'][0]['close']
    except Exception as e:print('  yahoo разбор',e);return None
    fmt='%Y-%m-%d' if interval=='1d' else '%Y-%m-%dT%H'
    out=[(time.strftime(fmt,time.gmtime(t)),c) for t,c in zip(ts,cl) if c is not None]
    if interval=='1d':out=out[:-1]                      # последний день может быть незакрытым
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
    T=[x[0] for x in d];C=[x[1] for x in d];print(f'\n=== {name} ({src}): {len(C)} дней ({T[0]} … {T[-1]})')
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
res['verdict_pooled_daily']='подтверждено' if pl and pl['mean']>pl['base'] and pl['p']<0.05 else 'не подтверждено'
print('справочно, дневки: DXY —',res['verdict_dxy_daily'],'| рынки вместе —',res['verdict_pooled_daily'])
# ===== ГЛАВНОЕ: DXY 4Ч из шести пар Dukascopy (часовые свечи BID) =====
PAIRS={'EURUSD':(1e5,-0.576),'USDJPY':(1e3,0.136),'GBPUSD':(1e5,-0.119),'USDCAD':(1e5,0.091),'USDSEK':(1e5,0.042),'USDCHF':(1e5,0.036)}
def duka_month(args):
    sym,y,m=args
    raw=get(f'https://datafeed.dukascopy.com/datafeed/{sym}/{y}/{m-1:02d}/BID_candles_hour_1.bi5')
    if not raw:return []
    try:data=lzma.decompress(raw,format=lzma.FORMAT_ALONE)
    except Exception:
        try:data=lzma.decompress(raw)
        except Exception as e:print('  bi5',sym,y,m,e);return []
    t0=calendar.timegm((y,m,1,0,0,0))
    out=[]
    if len(data)%24:print('  bi5 размер',sym,y,m,len(data));data=data[:len(data)//24*24]
    for t,o,c,lo,hi,v in struct.iter_unpack('>IIIIIf',data):
        if v>0:out.append((t0+t,c/PAIRS[sym][0]))
    return out
now=time.gmtime();jobs=[(s_,y,m) for s_ in PAIRS for y in range(2004,now.tm_year+1) for m in range(1,13) if (y,m)<=(now.tm_year,now.tm_mon)]
print(f'\nDukascopy: {len(jobs)} файлов…');t_=time.time()
with ThreadPoolExecutor(8) as ex:got=list(ex.map(duka_month,jobs))
FX={s_:{} for s_ in PAIRS}
for (s_,y,m),rows in zip(jobs,got):
    for t,c in rows:FX[s_][t]=c
print(' загружено за',round(time.time()-t_),'с:',{k:len(v) for k,v in FX.items()})
common=sorted(set.intersection(*[set(v) for v in FX.values()])) if all(FX.values()) else []
if len(common)>5000:
    import math
    dxy=[(t,50.14348112*math.prod(FX[s_][t]**PAIRS[s_][1] for s_ in PAIRS)) for t in common]
    # 4Ч по UTC: закрытие = последняя часовая свеча в окне
    b4={}
    for t,v in dxy:b4[t//14400]=(t,v)
    T4=[time.strftime('%Y-%m-%dT%H',time.gmtime(k*14400)) for k in sorted(b4)];C4=[b4[k][1] for k in sorted(b4)]
    print(f'DXY 4Ч (собран из 6 пар): {len(C4)} свечей ({T4[0]} … {T4[-1]}), последнее значение {C4[-1]:.2f}')
    # сверка с дневным DXY Yahoo, если есть
    dd=res['markets'].get('DXY',{})
    res['dxy4']={'bars':len(C4),'from':T4[0],'to':T4[-1],'last':round(C4[-1],3)}
    def block(T,C,label,H,store):
        r=test(T,C,H);o={}
        for side,lab in ((1,'long'),(-1,'short')):
            rows,pool=r[lab]['rows'],r[lab]['pool']
            if rows:
                m=sum(rows)/len(rows);b=sum(pool)/len(pool);p=pval(rows,[pool]*len(rows))
                o[lab]={'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(sum(1 for x in rows if x>0)/len(rows),3),'p':p,'events':r[lab]['events']}
                print(f'  {label} {"лонг" if side>0 else "шорт"} {H} св.: n={len(rows)}, в сторону сделки {m*100:+.2f}% (база {b*100:+.2f}%), прибыльных {o[lab]["win"]*100:.0f}%, p={p:.3f}')
            else:o[lab]={'n':0,'events':r[lab]['events']};print(f'  {label} {"лонг" if side>0 else "шорт"} {H} св.: сигналов нет')
            if store is not None and H==120:store[side][0].extend(rows);store[side][1].extend([pool]*len(rows))
        return o
    res['dxy4']['h120']=block(T4,C4,'DXY 4Ч',120,None);res['dxy4']['h30']=block(T4,C4,'DXY 4Ч',30,None)
    print('  сигналы DXY 4Ч 2025–2026: лонг',[e for e in res['dxy4']['h120']['long']['events'] if e[0]>='2025'],
          '| шорт',[e for e in res['dxy4']['h120']['short']['events'] if e[0]>='2025'])
    st={1:([],[]),-1:([],[])};res['fx4']={}
    for s_ in PAIRS:
        ks=sorted(FX[s_]);b={}
        for t in ks:b[t//14400]=FX[s_][t]
        T=[time.strftime('%Y-%m-%dT%H',time.gmtime(k*14400)) for k in sorted(b)];C=[b[k] for k in sorted(b)]
        o=block(T,C,s_+' 4Ч',120,st);res['fx4'][s_]={k:{kk:vv for kk,vv in v.items() if kk!='events'} for k,v in o.items()}
    for side,lab in ((1,'long'),(-1,'short')):
        rows,pools=st[side]
        if rows:
            m=sum(rows)/len(rows);b=sum(sum(p)/len(p) for p in pools)/len(rows);p=pval(rows,pools)
            res['fx4_pooled_'+lab]={'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(sum(1 for x in rows if x>0)/len(rows),3),'p':p}
            print(f'6 пар 4Ч вместе, {"лонг" if side>0 else "шорт"} 120 св.: n={len(rows)}, {m*100:+.2f}% (база {b*100:+.2f}%), прибыльных {res["fx4_pooled_"+lab]["win"]*100:.0f}%, p={p:.3f}')
    d=res['dxy4']['h120'].get('long',{});f=res.get('fx4_pooled_long',{})
    res['verdict_dxy4']='подтверждено' if d.get('n') and d['mean']>d['base'] and d['p']<0.025 else ('сигналов нет' if not d.get('n') else 'не подтверждено')
    res['verdict_fx4']='подтверждено' if f.get('n') and f['mean']>f['base'] and f['p']<0.025 else 'не подтверждено'
    print('\nВЕРДИКТ (главное, 4Ч): DXY —',res['verdict_dxy4'],'| 6 пар вместе —',res['verdict_fx4'])
else:
    print('Dukascopy: данных не хватило — главный замер 4Ч не выполнен');res['verdict_dxy4']='нет данных'
json.dump(res,open(ROOT+'/data/research/macd_wedge_tradfi.json','w'),ensure_ascii=False,indent=1)
