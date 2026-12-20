"""Гипотеза №19 — клин MACD v2, «как у Shinobi_Di» (по его скриншоту DXY 4Ч окт.2025–июль 2026; картинку v2 на BTC 4Ч
февраль 2023 он подтвердил 20.12 21:40: «да, очень похоже»). Правило ЗАМОРОЖЕНО и записано ДО прогона (коммит с этим файлом).
Песочница: на сайт ничего (решение Shinobi_Di 20.12).

ПРАВИЛО (4Ч, MACD 12/26/9 по закрытиям):
- красные точки — быстрая пересекает медленную сверху вниз, зелёные — снизу вверх; значение — быстрая MACD на этой свече;
- на свече i смотрим пересечения за последние 1500 свечей (до i, без заглядывания вперёд);
- верхняя грань: от САМОЙ ВЫСОКОЙ красной точки A — линия с наибольшим наклоном по более поздним красным
  (все они на линии или под ней); наклон < 0; касаний (красные точки ближе 10% размаха MACD окна) ≥3 вместе с A;
  от A до последнего касания ≥120 свечей (20 дней);
- нижняя грань: от первой зелёной точки после A — линия с наименьшим наклоном по более поздним зелёным
  (все на линии или над ней), нужно ≥3 зелёных после A; наклон < 0 и верхняя круче нижней (сходятся);
- сигнал: первое закрытие после последнего касания, где ОБЕ линии MACD выше верхней грани; один сигнал на клин;
- вход — закрытие сигнальной свечи. Зеркало для шорта — то же правило на перевёрнутом MACD.
ЗАМЕР: главный — лонг, все рынки вместе (BTC, ETH, BNB, LTC, ADA, XRP, LINK, DOGE, SOL; Binance спот 4Ч, вся история),
доход через 42 свечи (7 дней) против случайных свечей того же рынка (2000 повторов); подтверждено на истории, если
средний доход выше базы и p < 0,05. Справочно: 180 свечей (30 дней), только BTC, зеркальный шорт, с 2024 года.
Нужен интернет (Binance) → запуск через research.yml."""
import os,sys,csv,json,time,random,urllib.request
sys.stdout.reconfigure(line_buffering=True)
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
LB=1500;MINSPAN=120;TOUCH=3;TOL=0.10;H_=(42,180)

def ema(v,n):
    k=2/(n+1);o=[];m=None
    for x in v:m=x if m is None else m+k*(x-m);o.append(m)
    return o

def signals(M,S):
    """индексы сигнальных свечей (лонг) по правилу v2"""
    N=len(M);U=[];L=[]
    for i in range(35,N):
        if M[i-1]>=S[i-1] and M[i]<S[i]:U.append((i,M[i]))
        elif M[i-1]<=S[i-1] and M[i]>S[i]:L.append((i,M[i]))
    out=[];used=set();u0=l0=0;u1=l1=0
    for i in range(300,N):
        while u1<len(U) and U[u1][0]<i:u1+=1
        while l1<len(L) and L[l1][0]<i:l1+=1
        while u0<u1 and U[u0][0]<i-LB:u0+=1
        while l0<l1 and L[l0][0]<i-LB:l0+=1
        Ui=U[u0:u1];Li=L[l0:l1]
        if len(Ui)<TOUCH+1 or len(Li)<3:continue
        A=max(Ui,key=lambda p:p[1])
        if A[0] in used:continue
        after=[p for p in Ui if p[0]>A[0]]
        if len(after)<TOUCH-1:continue
        ku=max((p[1]-A[1])/(p[0]-A[0]) for p in after)
        if ku>=0:continue
        u=lambda x:A[1]+ku*(x-A[0])
        tol=TOL*(max(p[1] for p in Ui)-min(p[1] for p in Li))
        touch=[p for p in after if u(p[0])-p[1]<=tol]
        if len(touch)+1<TOUCH or touch[-1][0]-A[0]<MINSPAN:continue
        Lw=[p for p in Li if p[0]>A[0]]
        if len(Lw)<3:continue
        B=Lw[0];kl=min((p[1]-B[1])/(p[0]-B[0]) for p in Lw[1:])
        if not(kl<0 and ku<kl):continue
        if i<=touch[-1][0]:continue
        if M[i]>u(i) and S[i]>u(i) and not(M[i-1]>u(i-1) and S[i-1]>u(i-1)):
            used.add(A[0]);out.append(i)
    return out

def fetch(sym):
    path=ROOT+'/data/research/btc_4h_full.csv'
    if sym=='BTC' and os.path.exists(path):
        R=list(csv.reader(open(path)))[1:];return [r[0] for r in R],[float(r[1]) for r in R]
    out=[];start=1500000000000
    while True:
        url=f'https://data-api.binance.vision/api/v3/klines?symbol={sym}USDT&interval=4h&limit=1000&startTime={start}'
        js=None
        for k in range(3):
            try:js=json.load(urllib.request.urlopen(url,timeout=20));break
            except Exception as e:print('  повтор',sym,e);time.sleep(3)
        if js is None:raise SystemExit(f'{sym}: Binance не ответил')
        if not js:break
        out+=js;start=js[-1][0]+1
        if len(js)<1000:break
    now=time.time()*1000;out=[k for k in out if k[6]<now]
    return [time.strftime('%Y-%m-%dT%H',time.gmtime(k[0]/1000)) for k in out],[float(k[4]) for k in out]

def pooled(rows,label):
    if not rows:print(f'{label}: сигналов нет');return {'n':0}
    m=sum(r[0] for r in rows)/len(rows);b=sum(sum(r[1])/len(r[1]) for r in rows)/len(rows)
    w=sum(1 for r in rows if r[0]>0)/len(rows);random.seed(19)
    p=sum(1 for _ in range(2000) if sum(random.choice(r[1]) for r in rows)/len(rows)>=m)/2000
    print(f'{label}: n={len(rows)}, в сторону сделки {m*100:+.2f}% (база {b*100:+.2f}%), прибыльных {w*100:.0f}%, p={p:.4f}')
    return {'n':len(rows),'mean':round(m,4),'base':round(b,4),'win':round(w,3),'p':p}

if __name__=='__main__':
    COINS=sys.argv[1].split(',') if len(sys.argv)>1 else ['BTC','ETH','BNB','LTC','ADA','XRP','LINK','DOGE','SOL']
    res={'rule':'v2, см. шапку','coins':{}};acc={}
    for c in COINS:
        T,C=fetch(c);N=len(C)
        M=[a-b for a,b in zip(ema(C,12),ema(C,26))];S=ema(M,9)
        sig={1:signals(M,S),-1:signals([-x for x in M],[-x for x in S])}
        res['coins'][c]={'from':T[0],'to':T[-1],'bars':N}
        print(f'\n=== {c} 4Ч: {N} свечей ({T[0]} … {T[-1]}) | сигналов лонг {len(sig[1])}, шорт {len(sig[-1])}')
        for side,lab in ((1,'long'),(-1,'short')):
            res['coins'][c][lab+'_events']=[[T[i],C[i]] for i in sig[side]]
            for H in H_:
                pool=[side*(C[i+H]/C[i]-1) for i in range(300,N-H)]
                rows=[(side*(C[i+H]/C[i]-1),pool,T[i]) for i in sig[side] if i+H<N]
                acc.setdefault((side,H),[]).extend(rows)
                if rows:
                    m=sum(r[0] for r in rows)/len(rows);print(f'  {"лонг" if side>0 else "шорт"} {H}: n={len(rows)}, {m*100:+.2f}% (база {sum(pool)/len(pool)*100:+.2f}%), прибыльных {sum(1 for r in rows if r[0]>0)/len(rows)*100:.0f}%')
        print('  лонг-сигналы:',[T[i] for i in sig[1]])
    print('\n=== ИТОГ')
    for (side,H),rows in sorted(acc.items(),key=lambda x:(-x[0][0],x[0][1])):
        lab=('ЛОНГ' if side>0 else 'ШОРТ')+f' {H} св.'
        res[f'{"long" if side>0 else "short"}_{H}']=pooled([(r[0],r[1]) for r in rows],lab+' все рынки')
        res[f'{"long" if side>0 else "short"}_{H}_2024']=pooled([(r[0],r[1]) for r in rows if r[2]>='2024'],lab+' с 2024')
    L=res.get('long_42',{})
    res['verdict']='подтверждено на истории' if L.get('n') and L['mean']>L['base'] and L['p']<0.05 else 'не подтверждено'
    print('ВЕРДИКТ (лонг, все рынки, 42 свечи):',res['verdict'])
    json.dump(res,open(ROOT+'/data/research/macd_wedge2.json','w'),ensure_ascii=False,indent=1)
