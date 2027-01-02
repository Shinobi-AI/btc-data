"""20.12 (45): АВТО-НАКЛОННЫЕ — наблюдение, не сигнал (З1 не трогаем, правило — только после 10–15 живых случаев, З5).
Опорная точка = фрактал (k свечей с каждой стороны), известна только через k свечей — без заглядывания вперёд.
Сопротивление: две последние подтверждённые вершины, вторая ниже. Поддержка: два последних донышка, второе выше.
Пробой = закрытие за линией на buf (4Ч 0,3%, 1Д 1%). Пишет D.tl и строку в D.conf.now.tl.
Проверка на истории — tools/research/trendlines.py (вывод в журнале 20.12)."""
import csv,json,datetime as dt
D=json.load(open('data.json'))
def ms(s):
    f='%Y-%m-%dT%H' if 'T' in s else '%Y-%m-%d'
    return int(dt.datetime.strptime(s,f).replace(tzinfo=dt.timezone.utc).timestamp()*1000)
def load(path,tcol):
    R=[r for r in csv.DictReader(open(path)) if r.get(tcol)]
    now=dt.datetime.now(dt.timezone.utc).timestamp()*1000
    while R and ms(R[-1][tcol])+(14400000 if 'T' in R[-1][tcol] else 86400000)>now:R.pop()   # незакрытую свечу не берём
    return [r[tcol] for r in R],[float(r['high']) for r in R],[float(r['low']) for r in R],[float(r['close']) for r in R]
def calc(T,H,L,C,K,BUF,MAXAGE):
    N=len(C)
    def piv(A,hi):
        return [i for i in range(K,N-K) if A[i]==(max if hi else min)(A[i-K:i+K+1])]
    out={}
    for hi,key in ((1,'res'),(0,'sup')):
        A=H if hi else L;P=[p for p in piv(A,hi) if p+K<=N-1]
        best=None
        # самая свежая подходящая пара: вторая точка ниже (сопр.) / выше (подд.) первой
        for j in range(len(P)-1,0,-1):
            b=P[j]
            for a in reversed(P[:j]):
                if b-a<K or N-1-a>MAXAGE:break
                if (hi and A[b]<A[a]) or (not hi and A[b]>A[a]):
                    k=(A[b]-A[a])/(b-a);f=lambda x,a=a,k=k:A[a]+k*(x-a)
                    if any((hi and C[x]>f(x)*(1+BUF)) or (not hi and C[x]<f(x)*(1-BUF)) for x in range(a+1,b+1)):continue
                    best=(a,b,k,f);break
            if best:break
        if not best:out[key]=None;continue
        a,b,k,f=best;brk=None
        for x in range(b+1,N):
            if (hi and C[x]>f(x)*(1+BUF)) or (not hi and C[x]<f(x)*(1-BUF)):brk=x;break
        e=brk if brk is not None else N-1
        out[key]={'a':[ms(T[a]),round(A[a],1)],'b':[ms(T[b]),round(A[b],1)],'e':[ms(T[e]),round(f(e),1)],
                  'brk':[ms(T[brk]),round(C[brk],1),T[brk]] if brk is not None else None,'now':round(f(N-1),1),
                  'dist':round(C[-1]/f(N-1)-1,4),'bars_since':(N-1-brk) if brk is not None else None}
    out['last']=T[-1];out['close']=C[-1];return out
# 02.01 (327): 4Ч — ЛИНИЯ ПО ТРЁМ КАСАНИЯМ (v2, Shinobi_Di: «взял бы вершину 9–10 декабря и провёл по верхним»). v1 брал свежую вершину и
# ближайшую более высокую слева — и цеплялся за чужой уровень (61,5K от 01.12). Правило и проверка: tools/research/tl_4h_touch.py (2020–2026).
# Нет линии с тремя касаниями — v1, но только ближе 8% к цене. Вышли за линию и вернулись закрытием — «ложный пробой», линия живёт дальше.
def calc4(T,H,L,C,K=6,BUF=.003,AGE=240,TOL=.006):
    N=len(C);n=N-1;old=calc(T,H,L,C,K,BUF,AGE);out={'last':T[-1],'close':C[-1]}
    for s,key,A in ((1,'res',H),(-1,'sup',L)):
        P=[i for i in range(max(K,n-AGE),N-K) if A[i]*s==max(x*s for x in A[i-K:i+K+1])];best=None
        for i,a in enumerate(P):
            for b in P[i+1:]:
                if b-a<K:continue
                k=(A[b]-A[a])/(b-a);f=lambda x,a=a,k=k:A[a]+k*(x-a)
                if abs(k)/A[a]>.001 or f(n)<=0 or abs(C[n]/f(n)-1)>.08:continue
                t=[p for p in P if p>=a and abs(A[p]/f(p)-1)<=TOL]
                if len(t)<3 or n-t[-1]>60 or any((C[x]/f(x)-1)*s>BUF for x in range(a+1,t[-1]+1)):continue
                q=(len(t),t[-1],t[-1]-a)
                if best is None or q>best[0]:best=(q,a,b,f,t)
        if not best:
            x=old[key];out[key]=x if x and abs(x['dist'])<=.08 else None;continue
        _,a,b,f,t=best;br=fk=None
        for x in range(t[-1]+1,N):
            d=(C[x]/f(x)-1)*s
            if br is None and d>BUF:br=x
            elif br is not None and d<-BUF:fk,br=br,None
        e=n if br is None else br;pt=lambda x:[ms(T[x]),round(C[x],1),T[x]]
        out[key]={'a':[ms(T[a]),round(A[a],1)],'b':[ms(T[b]),round(A[b],1)],'e':[ms(T[e]),round(f(e),1)],'brk':pt(br) if br is not None else None,
                  'now':round(f(n),1),'dist':round(C[-1]/f(n)-1,4),'bars_since':n-br if br is not None else None,'t':[[ms(T[x]),round(A[x],1)] for x in t]}
        if fk is not None and br is None:out[key]['fake']=pt(fk)
    return out
TL={'rule':'авто-наклонные: 4Ч v2 (три касания), 1Д v1 — наблюдение, не сигнал','4h':calc4(*load('../data/binance_btc_4h.csv','time_utc')),
    '1d':calc(*load('../data/btc_daily.csv','date'),5,0.01,200)}
try:TL['test']={k:json.load(open(f'../data/research/trendlines_{k}.json')) for k in ('daily','4h')}
except Exception:pass
def line(tf,nm):
    z=TL[tf];parts=[]
    for key,up in (('res',1),('sup',0)):
        x=z.get(key)
        if not x:continue
        if x['brk'] and x['bars_since']<=(18 if tf=='4h' else 5):
            t=x['brk'][2];parts.append(('▲ пробой сопротивления' if up else '▼ пробой поддержки')+f" {nm} {t[8:10]}.{t[5:7]}"+(f" {t[11:13]}:00" if 'T' in t else ''))
        elif not x['brk'] and abs(x['dist'])<=0.15:   # 25.12 (168): дальше 15% от цены — устаревшая линия, в сводку не идёт
            parts.append(('под сопротивлением' if up else 'над поддержкой')+f" {nm} ${x['now']/1000:.1f}K ({x['dist']*100:+.1f}%)"+(f", ложный пробой {x['fake'][2][8:10]}.{x['fake'][2][5:7]}" if x.get('fake') else ''))
    return parts
D.setdefault('conf',{}).setdefault('now',{})['tl']=' · '.join(line('4h','4Ч')+line('1d','1Д')) or 'наклонных нет'
D['tl']=TL;json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print('наклонные:',D['conf']['now']['tl'])
