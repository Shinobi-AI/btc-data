# Счёт S без заглядывания: решение по закрытию дня i, исполнение по закрытию i+1; комиссия 0,1%; фандинг шорта 0,03%/день
import json,itertools
J=json.load(open('/home/claude/btc/tools/data.json'))
rows={}
for r in J['hist']+J['dayx']+J['day']:rows.setdefault(r[0],r)
d=sorted(rows);H=[rows[s][1] for s in d];L=[rows[s][2] for s in d];c=[rows[s][3] for s in d];n=len(d)
def sma(k):
  o=[None]*n;a=0
  for i in range(n):
    a+=c[i]
    if i>=k:a-=c[i-k]
    if i>=k-1:o[i]=a/k
  return o
def ema(a,k):
  o=[];e=a[0];al=2/(k+1)
  for v in a:e=e+al*(v-e);o.append(e)
  return o
s200,s50=sma(200),sma(50);m=[x-y for x,y in zip(ema(c,12),ema(c,26))]
def run(a0,a1,rule,fund=0.0003):
  bal=1000.;state=0;pend=None;e=None;pk=1000;mdd=0;tr=0;ent=None
  i0=next(i for i in range(n) if d[i]>=a0);i1=max(i for i in range(n) if d[i]<=a1)
  for i in range(i0,i1+1):
    if pend is not None and pend!=state:
      if state!=0:bal*=1+state*(c[i]/e-1);bal*=1-0.001
      if state<0:bal*=1-fund*(i-ent)
      state=pend;e=c[i];ent=i;tr+=1
      if state!=0:bal*=1-0.001
    v=bal*(1+state*(c[i]/e-1)) if state else bal
    if state<0:v*=1-fund*(i-ent)
    pk=max(pk,v);mdd=max(mdd,1-v/pk)
    pend=rule(i,state,e)
  return round(v),round(100*mdd),tr
def above(i,state):return s200[i] is None or (c[i]>s200[i]*1.02 if state!=1 else c[i]>s200[i]*0.98)
R={
 'лонг/кэш (сейчас)':lambda i,s,e:1 if above(i,s) else 0,
 'лонг/шорт по 200д':lambda i,s,e:1 if above(i,s) else -1,
 'шорт только при 50<200 и MACD<0':lambda i,s,e:1 if above(i,s) else (-1 if (s50[i] and s200[i] and s50[i]<s200[i] and m[i]<0) else 0),
 'шорт при 50<200, MACD<0, стоп 15%':lambda i,s,e:1 if above(i,s) else (0 if (s==-1 and c[i]>e*1.15) else (-1 if (s50[i] and s200[i] and s50[i]<s200[i] and m[i]<0 and not (s==0 and False)) else 0)),
 'шорт при цене <50д и MACD<0, выход >50д':lambda i,s,e:1 if above(i,s) else (-1 if (s50[i] and c[i]<s50[i] and m[i]<0) else 0),
 'шорт при пробое 20д мин и MACD<0, выход >20д макс':lambda i,s,e:1 if above(i,s) else (-1 if (i>20 and c[i]<min(L[i-20:i]) and m[i]<0) else (s if s==-1 and not (c[i]>max(H[i-20:i])) else 0)),
}
P=(('2015-06-01','2019-12-31'),('2020-01-01','2026-12-05'),('2015-06-01','2018-12-31'),('2019-01-01','2022-12-31'),('2023-01-01','2026-12-05'),('2015-06-01','2026-12-05'))
hold=lambda a,b:round(1000*c[max(i for i in range(n) if d[i]<=b)]/c[next(i for i in range(n) if d[i]>=a)])
print('(баланс, просадка%, сделок) · 2015–19 | 2020–26 | трети 15–18, 19–22, 23–26 | весь')
print('  держать:',[hold(a,b) for a,b in P])
for k,f in R.items():print(f'  {k:48}',[run(a,b,f) for a,b in P])
