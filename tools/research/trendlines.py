"""Авто-наклонные (линии тренда) — честная проверка пробоев.
Причинно: опорная точка (фрактал k свечей с каждой стороны) известна только через k свечей.
Линия сопротивления = две последние подтверждённые вершины, вторая ниже первой, между ними и до сигнала
ни одного закрытия выше линии. Пробой = закрытие выше линии на buf. Вход — следующее закрытие.
Симметрично: поддержка по двум растущим донышкам, пробой вниз.
Запуск: python3 trendlines.py [daily|4h]"""
import sys,csv,json,math,random
mode=sys.argv[1] if len(sys.argv)>1 else 'daily'
if mode=='daily':
    R=[r for r in csv.DictReader(open('/home/claude/btc-data/data/btc_daily.csv')) if r['date']>='2015-01-01']
    T=[r['date'] for r in R];K=5;H_=(7,14,30);BUF=0.01;MAXAGE=200
else:
    R=list(csv.DictReader(open('/home/claude/btc-data/data/btc_4h.csv')));T=[r['time_utc'] for r in R];K=6;H_=(6,18,42);BUF=0.003;MAXAGE=240
H=[float(r['high']) for r in R];L=[float(r['low']) for r in R];C=[float(r['close']) for r in R];N=len(C)
def pivots(A,hi):
    P=[]
    for i in range(K,N-K):
        w=A[i-K:i+K+1]
        if (hi and A[i]==max(w)) or (not hi and A[i]==min(w)): P.append(i)
    return P
PH,PL=pivots(H,1),pivots(L,0)
def lines_at(i,P,A,hi):
    """линия по двум последним подтверждённым к свече i точкам"""
    conf=[p for p in P if p+K<=i]
    if len(conf)<2:return None
    a,b=conf[-2],conf[-1]
    if b-a<K or i-a>MAXAGE:return None
    if hi and not A[b]<A[a]:return None
    if not hi and not A[b]>A[a]:return None
    k=(A[b]-A[a])/(b-a);f=lambda x:A[a]+k*(x-a)
    for x in range(a+1,i):   # линия должна быть «живой»: ни одного закрытия за ней до i
        if (hi and C[x]>f(x)) or (not hi and C[x]<f(x)):return None
    return a,b,f
def fwd(i,h):
    j=i+1+h
    return C[j]/C[i+1]-1 if j<N else None
ev=[];used=set()
for i in range(2*K,N-1):
    for hi in (1,0):
        r=lines_at(i,PH if hi else PL,H if hi else L,hi)
        if not r:continue
        a,b,f=r
        if (a,b,hi) in used:continue
        if (hi and C[i]>f(i)*(1+BUF)) or (not hi and C[i]<f(i)*(1-BUF)):
            used.add((a,b,hi));ev.append((i,1 if hi else -1,a,b))
def stat(xs):
    xs=[x for x in xs if x is not None]
    if not xs:return (0,None,None)
    m=sum(xs)/len(xs);w=sum(1 for x in xs if x>0)/len(xs);return (len(xs),m,w)
out={'mode':mode,'n_bars':N,'from':T[0],'to':T[-1],'events':len(ev)}
base={h:stat([fwd(i,h) for i in range(N-1)]) for h in H_}
print(f'{mode}: свечей {N} ({T[0]}…{T[-1]}), пробоев {len(ev)}')
for side,name in ((1,'пробой сопротивления ВВЕРХ'),(-1,'пробой поддержки ВНИЗ')):
    E=[e for e in ev if e[1]==side];print(f'\n{name}: n={len(E)}')
    for h in H_:
        n,m,w=stat([fwd(e[0],h) for e in E]);bn,bm,bw=base[h]
        sm=stat([side*fwd(e[0],h) if fwd(e[0],h) is not None else None for e in E])
        # случайная база: столько же случайных дней, 2000 раз — доля, где средняя ≥ нашей (в сторону сделки)
        pool=[side*fwd(i,h) for i in range(N-1) if fwd(i,h) is not None]
        if n:
            our=sm[1];random.seed(7);cnt=0
            for _ in range(2000):
                s=random.sample(pool,n);cnt+=(sum(s)/n>=our)
            p=cnt/2000
        else:p=None
        print(f'  {h:>3} свечей: средняя {m*100 if m is not None else 0:+.2f}% (база {bm*100:+.2f}%), в сторону пробоя {sm[2]*100 if sm[2] is not None else 0:.0f}% (база {(bw if side>0 else 1-bw)*100:.0f}%), p={p}')
        out.setdefault(name,{})[str(h)]={'n':n,'mean':m,'base':bm,'win_side':sm[2],'p':p}
print('\nпоследние 6 пробоев:')
for i,s,a,b in ev[-6:]: print(' ',T[i],'▲' if s>0 else '▼',f'{C[i]:.0f}','линия',T[a],'→',T[b])
json.dump(out,open(f'/home/claude/btc-data/data/research/trendlines_{mode}.json','w'),ensure_ascii=False,indent=1)
# --- совокупность: пробой × ветер компаса (hist col5 = ветер на дату, без заглядывания) ---
import bisect
Hh=json.load(open('/home/claude/btc-data/build/data.json'))['compass']['hist'];HD=[x[0] for x in Hh]
def wind(t):
    j=bisect.bisect_right(HD,t[:10])-1
    return Hh[j][5] if j>=0 else 0
print('\nсовокупность с ветром компаса:')
for side,name in ((1,'▲ вверх'),(-1,'▼ вниз')):
    for wv,wn in ((1,'попутный'),(-1,'встречный')):
        E=[e for e in ev if e[1]==side and (wind(T[e[0]])*side>0)==(wv>0)]
        h=H_[1];xs=[side*fwd(e[0],h) for e in E if fwd(e[0],h) is not None]
        if xs: print(f'  {name}, ветер {wn} для сделки: n={len(xs)}, в сторону пробоя {sum(1 for x in xs if x>0)/len(xs)*100:.0f}%, средняя {sum(xs)/len(xs)*100:+.2f}% за {h} свечей')
        out.setdefault('wind',{})[f'{name} {wn}']={'n':len(xs),'mean':(sum(xs)/len(xs) if xs else None)}
json.dump(out,open(f'/home/claude/btc-data/data/research/trendlines_{mode}.json','w'),ensure_ascii=False,indent=1)
