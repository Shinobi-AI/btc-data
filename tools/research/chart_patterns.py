import pandas as pd,numpy as np
d=pd.read_csv('/home/claude/btc-data/data/btc_daily.csv',parse_dates=['date']).set_index('date');d=d['2015-01-01':]
H,L,C=d.high.values,d.low.values,d.close.values;N=len(d);T=d.index
def zigzag(th):
    # причинный зигзаг: вершина/дно фиксируется только когда цена ушла от него на th (день подтверждения conf)
    piv=[];dirn=0;ei=0;ev=C[0]
    for i in range(1,N):
        if dirn>=0:
            if H[i]>ev and dirn==1 or dirn==0 and H[i]>ev: ev=H[i];ei=i;dirn=1 if dirn==0 and H[i]>C[0]*(1+th) else dirn
            if dirn==1 and L[i]<ev*(1-th): piv.append(('H',ei,ev,i));dirn=-1;ev=L[i];ei=i;continue
        if dirn<=0:
            if L[i]<ev and dirn==-1 or dirn==0 and L[i]<ev: ev=L[i];ei=i;dirn=-1 if dirn==0 and L[i]<C[0]*(1-th) else dirn
            if dirn==-1 and H[i]>ev*(1+th): piv.append(('L',ei,ev,i));dirn=1;ev=H[i];ei=i
    return piv
def fwd(i,h):
    j=i+1+h
    return C[j]/C[i+1]-1 if j<N else np.nan     # вход на следующем закрытии после сигнала
sig={}
def add(name,i,side):
    sig.setdefault(name,[]).append((i,side))
for th in (0.07,):
    P=zigzag(th)
    for k in range(4,len(P)):
        a,b,c,dd,e=P[k-4],P[k-3],P[k-2],P[k-1],P[k]
        x,y,z=P[k-2],P[k-1],P[k]
        # двойная вершина: H1, L, H2 (|H2-H1|<3%), подтверждение — закрытие ниже L после H2
        if x[0]=='H' and z[0]=='H' and abs(z[2]/x[2]-1)<0.03:
            nl=y[2]
            for i in range(z[3],min(N,z[3]+30)):
                if C[i]<nl: add('двойная вершина → SHORT',i,-1);break
        if x[0]=='L' and z[0]=='L' and abs(z[2]/x[2]-1)<0.03:
            nl=y[2]
            for i in range(z[3],min(N,z[3]+30)):
                if C[i]>nl: add('двойное дно → LONG',i,1);break
        # голова-плечи: H1,L1,H2,L2,H3 — голова выше плеч >3%, плечи близки (<8%), пробой шеи (мин L1,L2)
        if a[0]=='H' and c[0]=='H' and e[0]=='H' and c[2]>a[2]*1.03 and c[2]>e[2]*1.03 and abs(e[2]/a[2]-1)<0.08:
            nl=min(b[2],dd[2])
            for i in range(e[3],min(N,e[3]+30)):
                if C[i]<nl: add('голова-плечи → SHORT',i,-1);break
        if a[0]=='L' and c[0]=='L' and e[0]=='L' and c[2]<a[2]*0.97 and c[2]<e[2]*0.97 and abs(e[2]/a[2]-1)<0.08:
            nl=max(b[2],dd[2])
            for i in range(e[3],min(N,e[3]+30)):
                if C[i]>nl: add('перевёрнутая голова-плечи → LONG',i,1);break
        # Квазимодо (over-and-under): медвежий — H1, L1, H2>H1, L2<L1 (слом структуры); вход, когда цена вернулась к уровню H1
        if b[0]=='H' and dd[0]=='H' and c[0]=='L' and e[0]=='L' and dd[2]>b[2] and e[2]<c[2]:
            for i in range(e[3],min(N,e[3]+30)):
                if H[i]>=b[2]*0.99: add('квазимодо медвежий → SHORT',i,-1);break
        if b[0]=='L' and dd[0]=='L' and c[0]=='H' and e[0]=='H' and dd[2]<b[2] and e[2]>c[2]:
            for i in range(e[3],min(N,e[3]+30)):
                if L[i]<=b[2]*1.01: add('квазимодо бычий → LONG',i,1);break
# флаги: древко ≥15% за ≤10 дн., затем 5–15 дн. узкого боковика (<10% диапазон), пробой края боковика по закрытию
last={}
for i in range(25,N):
    for side,nm in ((1,'бычий флаг → LONG'),(-1,'медвежий флаг → SHORT')):
        if last.get(nm,-99)>i-10:continue
        for w in range(5,16):
            s=i-w   # начало флага
            pole=C[s]/C[s-10]-1
            if side*pole<0.15:continue
            hi=H[s:i].max();lo=L[s:i].min()
            if hi/lo-1>0.10:continue
            if (side>0 and C[i]>hi) or (side<0 and C[i]<lo):add(nm,i,side);last[nm]=i;break
base={h:np.nanmean([fwd(i,h)>0 for i in range(N-h-2)]) for h in (7,14,30)}
print(f'база роста: 7д {base[7]:.0%} · 14д {base[14]:.0%} · 30д {base[30]:.0%}\n')
for nm,L_ in sig.items():
    L_=sorted(set(L_));ev=[];lt=-99
    for i,s in L_:
        if i-lt>10:ev.append((i,s));lt=i
    row=[]
    for h in (7,14,30):
        x=np.array([fwd(i,h)*s for i,s in ev]);x=x[~np.isnan(x)]
        b=base[h] if ev[0][1]>0 else 1-base[h]
        row.append(f'{h}д: {np.mean(x>0):.0%} (база {b:.0%}) ср {np.mean(x):+.1%}')
    h1=[fwd(i,14)*s for i,s in ev if T[i].year<2021];h2=[fwd(i,14)*s for i,s in ev if T[i].year>=2021]
    print(f'{nm:34s} n={len(ev):2d} | '+' · '.join(row)+f' | 14д до/после 2021: {np.mean(np.array(h1)>0) if h1 else float("nan"):.0%}/{np.mean(np.array([v for v in h2 if v==v])>0) if h2 else float("nan"):.0%}')
