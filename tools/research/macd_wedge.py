"""Гипотеза №18 — клин MACD (метод Shinobi_Di). Правило записано в docs/HYPOTHESES.md до прогона.
Ниже нуля точки пересечений быстрой и медленной MACD образуют нисходящий клин остриём вниз.
Обе линии MACD закрылись выше верхней грани = смена тренда вверх (лонг).
Зеркало: выше нуля восходящий клин, обе линии закрылись ниже нижней грани → шорт.
Без заглядывания вперёд: на свече i берём только пересечения со свечей < i; вход — закрытие свечи i.
Запуск: python3 macd_wedge.py"""
import csv,json,random
W=6;TOL=0.25;APEX_SLACK=5

def ema(v,n):
    k=2/(n+1);o=[];m=None
    for x in v:m=x if m is None else m+k*(x-m);o.append(m)
    return o

def fit(P):
    """прямая по точкам (x,y): наименьшие квадраты; для двух точек — точная"""
    n=len(P);mx=sum(p[0] for p in P)/n;my=sum(p[1] for p in P)/n
    sxx=sum((p[0]-mx)**2 for p in P)
    if sxx==0:return None
    k=sum((p[0]-mx)*(p[1]-my) for p in P)/sxx
    return k,(lambda x,k=k,mx=mx,my=my:my+k*(x-mx))

def events(C,side):
    """side=+1: клин ниже нуля, пробой вверх; side=-1: зеркало выше нуля, пробой вниз"""
    M=[a-b for a,b in zip(ema(C,12),ema(C,26))];S=ema(M,9);N=len(C)
    # пересечения: 'hi' — быстрая пересекает медленную сверху вниз (верхняя точка), 'lo' — снизу вверх (нижняя)
    cr=[]
    for i in range(35,N):
        if M[i-1]>=S[i-1] and M[i]<S[i]:cr.append((i,'hi',M[i]))
        elif M[i-1]<=S[i-1] and M[i]>S[i]:cr.append((i,'lo',M[i]))
    ev=[];used=set();ci=0
    for i in range(36,N):
        while ci<len(cr) and cr[ci][0]<i:ci+=1
        # текущая серия: подряд идущие пересечения по нужную сторону нуля (ниже для лонга, выше для шорта)
        ser=[]
        for c in reversed(cr[:ci]):
            if c[2]*side>=0:break
            ser.append(c)
            if len(ser)==W:break
        ser.reverse()
        if not ser:continue
        U=[(c[0],c[2]) for c in ser if c[1]=='hi'];L=[(c[0],c[2]) for c in ser if c[1]=='lo']
        if len(U)<2 or len(L)<2:continue
        fu=fit(U);fl=fit(L)
        if not fu or not fl:continue
        ku,u=fu;kl,l=fl;x0=ser[0][0];last=ser[-1][0]
        if side>0:
            if not(ku<0 and kl<0 and ku<kl):continue          # обе вниз, верхняя круче — сходятся остриём вниз
        else:
            if not(ku>0 and kl>0 and kl>ku):continue          # зеркало: обе вверх, нижняя круче — остриём вверх
        h0=u(x0)-l(x0)
        if h0<=0:continue
        if max([abs(y-u(x)) for x,y in U]+[abs(y-l(x)) for x,y in L])>TOL*h0:continue   # точки «в приближении» к граням
        apex=x0+h0/(kl-ku)
        if apex<=last or i>apex+APEX_SLACK:continue
        key=(ser[0][0],side)
        if key in used:continue
        if side>0:
            hit=M[i]>u(i) and S[i]>u(i) and not(M[i-1]>u(i-1) and S[i-1]>u(i-1))
        else:
            hit=M[i]<l(i) and S[i]<l(i) and not(M[i-1]<l(i-1) and S[i-1]<l(i-1))
        if hit:
            used.add(key);ev.append((i,len(U),len(L),ser[0][0]))
    return ev,M,S

def run(name,T,C,H_,main=None):
    N=len(C)
    def fwd(i,h):return C[i+h]/C[i]-1 if i+h<N else None
    out={'name':name,'from':T[0],'to':T[-1],'bars':N}
    print(f'\n=== {name}: {N} свечей ({T[0]} … {T[-1]})')
    for side,lab in ((1,'клин ниже нуля → ЛОНГ'),(-1,'зеркало выше нуля → ШОРТ')):
        ev,M,S=events(C,side);res={}
        print(f'{lab}: сигналов {len(ev)}')
        for h in H_:
            xs=[side*fwd(e[0],h) for e in ev if fwd(e[0],h) is not None]
            pool=[side*fwd(i,h) for i in range(36,N) if fwd(i,h) is not None]
            if not xs or not pool:print(f'  {h}: нет данных');continue
            m=sum(xs)/len(xs);w=sum(1 for x in xs if x>0)/len(xs)
            bm=sum(pool)/len(pool);bw=sum(1 for x in pool if x>0)/len(pool)
            random.seed(18);cnt=sum(1 for _ in range(2000) if sum(random.sample(pool,len(xs)))/len(xs)>=m)
            p=cnt/2000
            print(f'  {h:>3} свечей: n={len(xs)}, в сторону сделки {m*100:+.2f}% (база {bm*100:+.2f}%), прибыльных {w*100:.0f}% (база {bw*100:.0f}%), p={p:.3f}')
            res[str(h)]={'n':len(xs),'mean':round(m,4),'base':round(bm,4),'win':round(w,3),'base_win':round(bw,3),'p':p}
        res['events']=[[T[e[0]],round(C[e[0]],2),e[1],e[2],T[e[3]]] for e in ev]
        for e in ev[-8:]:
            r=fwd(e[0],H_[-1]);print(f'    {T[e[0]]} цена {C[e[0]]:,.2f}  точек {e[1]}+{e[2]}  через {H_[-1]}: {"—" if r is None else f"{side*r*100:+.1f}%"}')
        out['long' if side>0 else 'short']=res
    return out

ROOT=__import__('os').path.abspath(__import__('os').path.join(__import__('os').path.dirname(__file__),'..','..'))
if __name__=='__main__':
    D=[r for r in csv.DictReader(open(ROOT+'/data/btc_daily.csv')) if r['date']>='2015-01-01']
    R={'btc_1d':run('BTC 1Д',[r['date'] for r in D],[float(r['close']) for r in D],(7,14,30))}
    B=list(csv.DictReader(open(ROOT+'/data/binance_btc_4h.csv')))
    R['btc_4h']=run('BTC 4Ч (Binance, с 07.2026 — справочно)',[r['time_utc'] for r in B],[float(r['close']) for r in B],(6,18,42))
    X=[r for r in csv.DictReader(open(ROOT+'/data/fred_DTWEXBGS.csv')) if r['DTWEXBGS'] not in ('','.')]
    R['usd_broad']=run('Индекс доллара FRED DTWEXBGS 1Д (замена DXY — справочно)',[r['date'] for r in X],[float(r['DTWEXBGS']) for r in X],(7,14,30))
    json.dump(R,open(ROOT+'/data/research/macd_wedge.json','w'),ensure_ascii=False,indent=1)
