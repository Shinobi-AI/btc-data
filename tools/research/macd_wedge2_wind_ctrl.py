"""№20, контроль (записан до прогона): ветер сам по себе даёт плюс — поэтому база = случайные свечи той же монеты
С ТЕМ ЖЕ ветром (+1). Клин по ветру полезен, только если бьёт эту базу: p < 0,05. Плюс: сколько независимых моментов
(сигналы разных монет в одну неделю — это один момент рынка)."""
import os,sys,json,bisect,random
sys.path.insert(0,os.path.dirname(__file__))
from macd_wedge2 import signals,fetch,ema,ROOT
sys.stdout.reconfigure(line_buffering=True)
H=json.load(open(ROOT+'/build/data.json'))['compass']['hist'];HD=[x[0] for x in H]
def wind(t):
    j=bisect.bisect_left(HD,t[:10])-1
    return H[j][5] if j>=0 else None
rows=[];h=42
for c in ['BTC','ETH','BNB','LTC','ADA','XRP','LINK','DOGE','SOL']:
    T,C=fetch(c);N=len(C);W=[wind(t) for t in T]
    M=[a-b for a,b in zip(ema(C,12),ema(C,26))];S=ema(M,9)
    pool=[C[i+h]/C[i]-1 for i in range(300,N-h) if W[i]==1]
    allp=[C[i+h]/C[i]-1 for i in range(300,N-h)]
    print(f'{c}: средний доход за 7 дн. — все свечи {sum(allp)/len(allp)*100:+.2f}%, свечи с попутным ветром {sum(pool)/len(pool)*100:+.2f}% (n={len(pool)})')
    for i in signals(M,S):
        if i+h<N and W[i]==1:rows.append((C[i+h]/C[i]-1,pool,c,T[i]))
m=sum(r[0] for r in rows)/len(rows);b=sum(sum(r[1])/len(r[1]) for r in rows)/len(rows)
random.seed(21);p=sum(1 for _ in range(5000) if sum(random.choice(r[1]) for r in rows)/len(rows)>=m)/5000
srt=sorted(r[0] for r in rows);med=(srt[len(srt)//2-1]+srt[len(srt)//2])/2 if len(srt)%2==0 else srt[len(srt)//2]
wk=sorted(set(r[3][:7] for r in rows))
print(f'\nКЛИН ПО ВЕТРУ против свечей с тем же ветром: n={len(rows)}, {m*100:+.2f}% (база по ветру {b*100:+.2f}%), медиана {med*100:+.2f}%, p={p:.4f}')
print('без самого большого случая:',f'{(sum(srt)-srt[-1])/(len(srt)-1)*100:+.2f}%')
print('независимых моментов (месяцев):',len(wk),wk)
json.dump({'n':len(rows),'mean':m,'base_wind':b,'median':med,'p':p,'months':wk},open(ROOT+'/data/research/macd_wedge2_wind_ctrl.json','w'),ensure_ascii=False,indent=1)
