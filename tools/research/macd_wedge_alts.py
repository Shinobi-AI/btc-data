"""Гипотеза №18, проверка на ЧУЖИХ рынках (песочница; на сайт ничего не идёт — решение Shinobi_Di 20.12 19:41).
Записано ДО прогона (коммит с этим файлом — метка времени):
- правило клина — macd_wedge.py без единой правки (MACD 12/26/9, до 6 пересечений, ≥2+2 точки, допуск 25%, вершина +5);
- рынки: Binance спот 1Ч, вся история: ETH, BNB, LTC, ADA, XRP, LINK, DOGE, SOL (USDT);
- главный замер: все лонг-сигналы вместе, доход через 168 свечей (7 дней) в сторону сделки;
  база — случайные свечи ТОЙ ЖЕ монеты (по одной на каждый сигнал), 2000 повторов, p = доля повторов не хуже нашего;
- подтверждено на чужих рынках, если общий средний доход выше базы и p < 0,05. Иначе — не подтверждено;
- справочно: по каждой монете, отдельно 2024–2026, зеркальный шорт тем же способом.
Нужен интернет → запуск через research.yml. Свечи — во временную папку, в репозиторий только итог."""
import os,sys,json,time,random,urllib.request
sys.path.insert(0,os.path.dirname(__file__))
from macd_wedge import events,ROOT
H=168
COINS=['ETH','BNB','LTC','ADA','XRP','LINK','DOGE','SOL']

def fetch(sym):
    out=[];start=1500000000000
    while True:
        url=f'https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=1h&limit=1000&startTime={start}'
        for k in range(5):
            try:js=json.load(urllib.request.urlopen(url,timeout=30));break
            except Exception as e:print('повтор',sym,e);time.sleep(3)
        else:raise SystemExit(f'{sym}: Binance не ответил')
        if not js:break
        out+=js;start=js[-1][0]+1
        if len(js)<1000:break
    now=time.time()*1000;out=[k for k in out if k[6]<now]
    return [time.strftime('%Y-%m-%dT%H',time.gmtime(k[0]/1000)) for k in out],[float(k[4]) for k in out]

def pooled(rows,label):
    """rows: (монета, доход в сторону сделки, пул случайных доходов этой монеты)"""
    if not rows:print(f'{label}: сигналов нет');return {'n':0}
    m=sum(r[1] for r in rows)/len(rows);b=sum(sum(r[2])/len(r[2]) for r in rows)/len(rows)
    w=sum(1 for r in rows if r[1]>0)/len(rows)
    random.seed(18);cnt=0
    for _ in range(2000):
        cnt+=(sum(random.choice(r[2]) for r in rows)/len(rows)>=m)
    p=cnt/2000
    print(f'{label}: n={len(rows)}, в сторону сделки {m*100:+.2f}% (база тех же монет {b*100:+.2f}%), прибыльных {w*100:.0f}%, p={p:.4f}')
    return {'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(w,3),'p':p}

res={'rule':'macd_wedge.py без правок, 1Ч, 168 свечей','coins':{}}
allrows={1:[],-1:[]};recent={1:[],-1:[]}
for c in COINS:
    T,C=fetch(c);N=len(C);res['coins'][c]={'from':T[0],'to':T[-1],'bars':N}
    print(f'\n=== {c}: {N} свечей ({T[0]} … {T[-1]})')
    for side in (1,-1):
        ev,_,_=events(C,side)
        pool=[side*(C[i+H]/C[i]-1) for i in range(36,N-H)]
        rows=[(c,side*(C[e[0]+H]/C[e[0]]-1),pool) for e in ev if e[0]+H<N]
        allrows[side]+=rows;recent[side]+=[r for r,e in zip(rows,ev) if T[e[0]]>='2024-01-01']
        if rows:
            m=sum(r[1] for r in rows)/len(rows);b=sum(pool)/len(pool)
            print(f'  {"лонг" if side>0 else "шорт"}: n={len(rows)}, {m*100:+.2f}% (база {b*100:+.2f}%), прибыльных {sum(1 for r in rows if r[1]>0)/len(rows)*100:.0f}%')
            res['coins'][c]['long' if side>0 else 'short']={'n':len(rows),'mean':round(m,4),'base':round(b,4),
              'events':[[T[e[0]],C[e[0]]] for e in ev if e[0]+H<N]}
        else:print(f'  {"лонг" if side>0 else "шорт"}: сигналов нет')
print('\n=== ИТОГ (главный замер — лонг, все монеты вместе)')
res['long_all']=pooled(allrows[1],'ЛОНГ все монеты')
res['long_2024']=pooled(recent[1],'ЛОНГ с 2024 (справочно)')
res['short_all']=pooled(allrows[-1],'ШОРТ все монеты (справочно)')
L=res['long_all'];res['verdict']=('подтверждено на чужих рынках' if L.get('n') and L['mean']>L['base'] and L['p']<0.05 else 'не подтверждено на чужих рынках')
print('ВЕРДИКТ:',res['verdict'])
os.makedirs(ROOT+'/data/research',exist_ok=True)
json.dump(res,open(ROOT+'/data/research/macd_wedge_alts.json','w'),ensure_ascii=False,indent=1)
