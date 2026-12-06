exec(open('stress_grid.py').read().split("res=[];ev=[]")[0])
idx=VAR['N+L'];F=ema(idx,7);S=ema(idx,45)
def evs(zf,dirn,gap=30):
  o=[];last=-99
  for i in range(1,n):
    if None in (F[i],S[i],F[i-1],S[i-1]) or d[i]<'2016-06-01':continue
    if zf(S[i]) and ((dirn>0 and F[i-1]<=S[i-1] and F[i]>S[i]) or (dirn<0 and F[i-1]>=S[i-1] and F[i]<S[i])) and i-last>=gap:o.append(i);last=i
  return o
def show(t,ii):
  print('\n'+t)
  for i in ii:
    r90=f90[i];mn=min(L[i+1:i+91])/c[i]-1 if i+90<n else None
    print(f'  {d[i]}  цена {c[i]:>7}  медл {S[i]:+.0f}  через 90д {"" if r90 is None else f"{r90*100:+.0f}%"}  худшая просадка 90д {"" if mn is None else f"{mn*100:+.0f}%"}')
show('СИГНАЛ «РИСК РАЗВОРАЧИВАЕТСЯ» (быстрая вниз через медленную, медленная > +30) — медвежий',evs(lambda v:v>=30,-1))
show('СИГНАЛ «ВЫДОХ ПРОДАВЦОВ» (быстрая вниз через медленную, медленная < −30) — бычий',evs(lambda v:v<=-30,-1))
k=n-1
print('\nСЕЙЧАС',d[k],'N+L быстрая',round(F[k]),'медленная',round(S[k]),'| M+N+L было −15')
print('части сейчас: кредит (1−ранг NFCI)',round(RN[k],2),'пособия (1−ранг)',round(RL[k],2),'MVRV ранг',round(RM[k],2))
# T2 с фильтром: 90 дней после медвежьего сигнала лонги запрещены; после бычьего — шорты запрещены
bear=set();bull=set()
for i in evs(lambda v:v>=30,-1):bear.update(range(i,i+90))
for i in evs(lambda v:v<=-30,-1):bull.update(range(i,i+90))
import importlib
def hedge(a0,a1,days=90,short=False):
  bal=1000.;hb=1000.;mdd=0;pk=1000;mdb=0;pkb=1000;i0=None
  for i in range(n-1):
    if d[i]<a0 or d[i]>a1:continue
    r=c[i+1]/c[i]-1
    p=1
    if i in bear:p=-1 if short else 0
    bal*=1+p*r-(0.001 if (i in bear)!=((i-1) in bear) else 0);hb*=1+r
    pk=max(pk,bal);mdd=max(mdd,1-bal/pk);pkb=max(pkb,hb);mdb=max(mdb,1-hb/pkb)
  return round(bal),round(100*mdd),round(hb),round(100*mdb)
print('\nСчёт «держать BTC, но уходить в кэш на 90 дн. после медвежьего сигнала» (баланс, просадка | просто держать, просадка):')
for a0,a1 in (('2016-06-01','2019-12-31'),('2020-01-01','2026-12-31')):print(' ',a0[:4],'–',a1[:4],hedge(a0,a1),' | со шортом x1:',hedge(a0,a1,short=True)[:2])
