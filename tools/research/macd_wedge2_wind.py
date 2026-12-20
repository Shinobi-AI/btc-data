"""Гипотеза №20 — клин MACD v2 (№19) × ветер макро-компаса. Идея Kairos, Shinobi_Di: «да» (20.12 21:46).
Записано ДО прогона (коммит с этим файлом):
- сигналы — macd_wedge2.signals без единой правки, 9 монет Binance 4Ч;
- ветер компаса — build/data.json compass.hist, колонка 5 (+1 попутный, −1 встречный, 0 нейтральный),
  берём последнюю запись СТРОГО РАНЬШЕ дня сигнала (без заглядывания);
- главный замер: лонг-сигналы при ветре +1, доход через 42 свечи (7 дней) против случайных свечей той же монеты
  (2000 повторов); фильтр работает, если средний доход выше базы, p < 0,05 И группа «по ветру» лучше группы «против ветра»;
- справочно: 180 свечей, доля прибыльных, зеркальный шорт при ветре −1.
Песочница: на сайт ничего (решение Shinobi_Di). Нужен интернет → research.yml."""
import os,sys,json,bisect,random
sys.path.insert(0,os.path.dirname(__file__))
from macd_wedge2 import signals,fetch,ema,ROOT
sys.stdout.reconfigure(line_buffering=True)
H=json.load(open(ROOT+'/build/data.json'))['compass']['hist'];HD=[x[0] for x in H]
def wind(t):
    j=bisect.bisect_left(HD,t[:10])-1
    return H[j][5] if j>=0 else None
G={}
for c in ['BTC','ETH','BNB','LTC','ADA','XRP','LINK','DOGE','SOL']:
    T,C=fetch(c);N=len(C)
    M=[a-b for a,b in zip(ema(C,12),ema(C,26))];S=ema(M,9)
    for side in (1,-1):
        sig=signals(M,S) if side>0 else signals([-x for x in M],[-x for x in S])
        for h in (42,180):
            pool=[side*(C[i+h]/C[i]-1) for i in range(300,N-h)]
            for i in sig:
                if i+h>=N:continue
                w=wind(T[i])
                if w is None:continue
                G.setdefault((side,h,w*side),[]).append((side*(C[i+h]/C[i]-1),pool,c,T[i]))
    print(c,'готово')
res={}
def stat(rows):
    if not rows:return {'n':0}
    m=sum(r[0] for r in rows)/len(rows);b=sum(sum(r[1])/len(r[1]) for r in rows)/len(rows)
    random.seed(20);p=sum(1 for _ in range(2000) if sum(random.choice(r[1]) for r in rows)/len(rows)>=m)/2000
    return {'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(sum(1 for r in rows if r[0]>0)/len(rows),3),'p':p,
            'cases':[[r[2],r[3],round(r[0],4)] for r in rows]}
NM={1:'ПО ветру',-1:'ПРОТИВ ветра',0:'ветер нейтральный'}
for side in (1,-1):
    for h in (42,180):
        for w in (1,0,-1):
            s=stat(G.get((side,h,w),[]));res[f'{"long" if side>0 else "short"}_{h}_{w}']=s
            if s['n']:print(f'{"ЛОНГ" if side>0 else "ШОРТ"} {h} св., {NM[w]}: n={s["n"]}, {s["mean"]*100:+.2f}% (база {s["base"]*100:+.2f}%), прибыльных {s["win"]*100:.0f}%, p={s["p"]:.3f}')
            else:print(f'{"ЛОНГ" if side>0 else "ШОРТ"} {h} св., {NM[w]}: сигналов нет')
a=res['long_42_1'];b=res['long_42_-1']
ok=a.get('n') and a['mean']>a['base'] and a['p']<0.05 and (not b.get('n') or a['mean']>b['mean'])
res['verdict']='фильтр работает (на истории)' if ok else 'не подтверждено'
print('ВЕРДИКТ:',res['verdict'])
for r in a.get('cases',[]):print('  по ветру:',r)
json.dump(res,open(ROOT+'/data/research/macd_wedge2_wind.json','w'),ensure_ascii=False,indent=1)
