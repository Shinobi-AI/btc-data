"""28.12.2026 · Глубже: «дешёвые деньги → в риск, дорогие → из риска» (Shinobi_Di: «углубись, поищи закономерность»).
Сигнал: быстрая линия экономики (EMA20 индекса цены денег P, как в build/macro_compass.py) пересекает 0 и через k дней всё ещё по ту
сторону; повтор в ту же сторону ближе m дней не считается. Индекс без подглядывания: NFCI — первая публикация с даты выхода, доллар с
запаздыванием 7 дн., z-оценки по растущему окну. Проверяем: 1) из чего сигнал (каждая часть отдельно, без NFCI), 2) чувствительность к k, m
и горизонту, 3) сторона «дорогих денег»: не направление, а глубина просадки. База — случайные даты (5000 проб). Вывод — в конце файла."""
import csv, math, datetime as dt, os, random, bisect, json
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H));DD=R+'/data'
B={};[B.__setitem__(r['date'],float(r['close'])) for r in csv.DictReader(open(DD+'/btc_daily.csv'))];BD=sorted(B)
d0,d1=dt.date(2013,1,1),dt.date.fromisoformat(BD[-1]);CAL=[d0+dt.timedelta(days=i) for i in range((d1-d0).days+1)]
def series(name,lag):
    obs=sorted((dt.date.fromisoformat(r[0]),float(r[1])) for r in list(csv.reader(open(f'{DD}/fred_{name}.csv')))[1:] if r[1] not in ('','.'))
    out=[];j=-1
    for d in CAL:
        t=d-dt.timedelta(days=lag)
        while j+1<len(obs) and obs[j+1][0]<=t:j+=1
        out.append(obs[j][1] if j>=0 else None)
    return out
def first(name):
    obs=sorted((dt.date.fromisoformat(r['published']),float(r[name])) for r in csv.DictReader(open(f'{DD}/fred_{name}_first.csv')))
    out=[];j=-1
    for d in CAL:
        while j+1<len(obs) and obs[j+1][0]<=d:j+=1
        out.append(obs[j][1] if j>=0 else None)
    return out
def chg(a,n,log=False):
    o=[None]*len(a)
    for i in range(n,len(a)):
        if a[i] is not None and a[i-n] is not None:o[i]=(math.log(a[i])-math.log(a[i-n])) if log else a[i]-a[i-n]
    return o
def zs(a):
    o=[None]*len(a);n=0;s1=s2=0.0
    for i,x in enumerate(a):
        if x is None:continue
        n+=1;s1+=x;s2+=x*x
        if n>=365:m=s1/n;o[i]=x/max(s2/n-m*m,1e-12)**.5
    return o
def ema(a,n):
    k=2/(n+1);e=None;o=[None]*len(a)
    for i,x in enumerate(a):
        if x is None:continue
        e=x if e is None else x*k+e*(1-k);o[i]=e
    return o
A=zs(chg(series('DFII10',1),126));Bd=zs(chg(series('DTWEXBGS',7),126,True));Cn=zs(chg(first('NFCI'),126))
def P_of(parts):
    return [None if any(v is None for v in vs) else -sum(vs)/len(vs) for vs in zip(*parts)]
VAR={'все три (как на сайте)':[A,Bd,Cn],'без NFCI (доходность+доллар)':[A,Bd],'только реальная доходность':[A],'только доллар':[Bd],'только NFCI':[Cn]}
DS=[d.isoformat() for d in CAL]
def px(d):i=bisect.bisect_right(BD,d)-1;return B[BD[i]] if i>=0 else None
def plus(d,n):return (dt.date.fromisoformat(d)+dt.timedelta(days=n)).isoformat()
def signals(F,k=7,m=56,start='2016-01-01'):
    S=[];last={1:'2000-01-01',-1:'2000-01-01'}
    for i in range(1,len(F)-k):
        a,b=F[i-1],F[i]
        if a is None or b is None or DS[i]<start:continue
        for dr in (1,-1):
            if a*dr<=0<b*dr and F[i+k] is not None and F[i+k]*dr>0:
                sd=DS[i+k]
                if (dt.date.fromisoformat(sd)-dt.date.fromisoformat(last[dr])).days<m:continue
                last[dr]=sd;S.append((sd,dr))
    return S
def outcome(sd,h):
    e=plus(sd,h)
    if e>BD[-1]:return None
    p0=px(sd);seg=[B[x] for x in BD if sd<=x<=e]
    return px(e)/p0-1,min(seg)/p0-1
ALLD=[d for d in BD if '2016-01-01'<=d<=plus(BD[-1],-180)]
random.seed(11)
def base(h,k):
    res=sorted(sum(outcome(d,h)[0]>0 for d in random.sample([x for x in ALLD if plus(x,h)<=BD[-1]],k))/k for _ in range(3000))
    return res
BASE={}
def stat(S,dr,h):
    v=[outcome(d,h) for d,x in S if x==dr];v=[x for x in v if x]
    if not v:return None
    r=sorted(x[0] for x in v);dd=sorted(x[1] for x in v);n=len(r);up=sum(x>0 for x in r)
    key=(h,n)
    if key not in BASE:BASE[key]=base(h,n)
    bs=BASE[key];p=(sum(x>=up/n for x in bs) if dr>0 else sum(x<=up/n for x in bs))/len(bs)
    return {'n':n,'up':up,'med':round(r[n//2]*100),'dd':round(dd[n//2]*100),'p':round(p*100,1)}
out={}
print('1) ИЗ ЧЕГО СИГНАЛ (k=7, m=56, 120 дн.)')
for nm,parts in VAR.items():
    F=ema(P_of(parts),20);S=signals(F)
    u=stat(S,1,120);d=stat(S,-1,120);out[nm]={'up':u,'dn':d}
    print(f'  {nm:32} ▲ {u["up"]}/{u["n"]} медиана {u["med"]:+}% случайно {u["p"]}% | ▼ ниже {d["n"]-d["up"]}/{d["n"]} медиана {d["med"]:+}% случайно {d["p"]}%')
F=ema(P_of(VAR['все три (как на сайте)']),20)
print('\n2) ЧУВСТВИТЕЛЬНОСТЬ (все три): ▲ выше / n')
grid=[]
for k in (3,7,14):
    row=[]
    for m in (28,56,91):
        S=signals(F,k,m);u=stat(S,1,120);row.append(f'{u["up"]}/{u["n"]}');grid.append((k,m,u['up'],u['n']))
    print(f'  подтверждение {k:2} дн.: повтор 28/56/91 дн. →',' · '.join(row))
S=signals(F)
print('  горизонт (k=7,m=56):',' · '.join(f'{h} дн. {stat(S,1,h)["up"]}/{stat(S,1,h)["n"]} ({stat(S,1,h)["med"]:+}%)' for h in (30,60,90,120,180,270,365)))
print('\n3) ДОРОГИЕ ДЕНЬГИ — глубина просадки за 120 дн. (медиана худшей точки)')
alls=sorted(outcome(d,120)[1] for d in ALLD[::3]);print('  все дни:',round(alls[len(alls)//2]*100),'%')
print('  после ▲:',stat(S,1,120)['dd'],'% · после ▼:',stat(S,-1,120)['dd'],'%')
# цена денег ниже нуля (весь период «дорогие»), а не момент пересечения
def regime(h):
    g={1:[],-1:[]}
    for i,d in enumerate(DS):
        if d<'2016-01-01' or plus(d,h)>BD[-1] or F[i] is None or i%3:continue
        o=outcome(d,h)
        if o:g[1 if F[i]>0 else -1].append(o)
    return {s:(len(v),round(sum(x[0]>0 for x in v)/len(v)*100),round(sorted(x[1] for x in v)[len(v)//2]*100)) for s,v in g.items()}
print('  весь период: быстрая выше 0 (дешёвые) / ниже 0 (дорогие) → (дней, рост %, медиана просадки %):',regime(120))
json.dump({'parts':out,'grid':grid},open(R+'/data/research/macro_zero_deep.json','w'),ensure_ascii=False,indent=1)
# ИТОГ 28.12.2026 (k=7, m=56, 120 дн., с 2016):
#  все три (как на сайте): ▲ BTC выше 11/13, медиана +38%, случайно так же 5%; ▼ ниже 8/14 — слабо (16%).
#  без NFCI: ▲ 13/16 (+43%, 6%); ▼ ниже 10/15 (−14%, случайно 2,8%) — сторона «дорогих денег» проявляется.
#  только реальная доходность ▲ 13/15 (+52%, 2,5%); только доллар ▲ 13/15 (+33%, 2,5%); только NFCI — шум (10/18, 74%).
#  Подтверждение 3/7/14 дн. и повтор 28/56/91 дн.: 11–12 из 13–15 — устойчиво. Горизонт: 60 дн. 7/13 (рано), 90–270 дн. 11/13.
#  Пока быстрая под нулём, медиана худшей точки за 120 дн. −18% против −11% выше нуля: дорогие деньги — глубже просадки.
#  Осторожно: проверено 5 вариантов — «без NFCI» выбран после проверки, это подгонка до живых случаев. Сайт не меняем; в журнал (З6).
