"""Блоки (боковики) — честная проверка выхода: вход на закрытии свечи выхода+1, сравнение с обычными днями и случайной выборкой."""
import sys,random,json;sys.path.insert(0,'/home/claude/btc-data/build')
from ranges import load,boxes
out={}
for tf,(p,tc,mn,H_) in {'1d':('/home/claude/btc-data/data/btc_daily.csv','date',10,(7,14,30)),'4h':('/home/claude/btc-data/data/binance_btc_4h.csv','time_utc',12,(6,18,42))}.items():
    T,O,Hh,L,C=load(p,tc);N=len(C)
    if tf=='1d':
        k=next(i for i,t in enumerate(T) if t>='2015-01-01');T,O,Hh,L,C=T[k:],O[k:],Hh[k:],L[k:],C[k:];N=len(C)
    B=[b for b in boxes(T,O,Hh,L,C,3.0,mn) if b['brk'] is not None]
    f=lambda i,h:C[i+1+h]/C[i+1]-1 if i+1+h<N else None
    print(f'\n{tf}: свечей {N}, закрытых блоков {len(B)}')
    for side,nm in ((1,'выход ВВЕРХ'),(-1,'выход ВНИЗ')):
        E=[b['j'] for b in B if b['brk']==side]
        for h in H_:
            xs=[side*f(i,h) for i in E if f(i,h) is not None];pool=[side*f(i,h) for i in range(N-1) if f(i,h) is not None]
            if not xs:continue
            m=sum(xs)/len(xs);random.seed(7);p_=sum(sum(random.sample(pool,len(xs)))/len(xs)>=m for _ in range(2000))/2000
            print(f'  {nm} n={len(xs)} {h:>3} свечей: в сторону выхода {sum(x>0 for x in xs)/len(xs)*100:.0f}% (база {sum(x>0 for x in pool)/len(pool)*100:.0f}%), средняя {m*100:+.2f}% (база {sum(pool)/len(pool)*100:+.2f}%), p={p_}')
            out[f'{tf} {nm} {h}']={'n':len(xs),'mean':m,'p':p_}
json.dump(out,open('/home/claude/btc-data/data/research/ranges_test.json','w'),ensure_ascii=False,indent=1)
