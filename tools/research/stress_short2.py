exec(open('stress_short.py').read().split("P=((")[0])
import itertools
lo20=[min(L[max(0,i-20):i]) if i>=20 else None for i in range(n)]
hi20=[max(H_[max(0,i-20):i]) if i>=20 else None for i in range(n)]
sma50=[None]*n;acc=0
for i in range(n):
  acc+=c[i]
  if i>=50:acc-=c[i-50]
  if i>=49:sma50[i]=acc/50
TRIG={'сразу':lambda i:True,'MACD<0':lambda i:m[i]<0,'пробой 20д мин':lambda i:lo20[i] is not None and c[i]<lo20[i],'цена<50д':lambda i:sma50[i] is not None and c[i]<sma50[i],
      'MACD<0 и <200д':lambda i:m[i]<0 and sma[i] is not None and c[i]<sma[i],'пробой 20д и MACD<0':lambda i:lo20[i] is not None and c[i]<lo20[i] and m[i]<0}
def sim2(a0,a1,trig,stop,exitm,hold):
  bal=1000.;pk=1000;mdd=0;state=1;until=-1;entry=None;ns=0
  for i in range(n-1):
    if d[i]<a0 or d[i]>a1:continue
    if i in bears:until=i+hold
    if i<until:
      want=state if state==-1 else 0
      if state!=-1 and TRIG[trig](i):want=-1;entry=c[i];ns+=1
      if state==-1:
        if stop and c[i]>=entry*(1+stop):want=0
        elif exitm=='пробой 20д макс' and hi20[i] and c[i]>hi20[i]:want=0
        elif exitm=='MACD>0' and m[i]>0:want=0
    else:want=1
    if want!=state:bal*=1-0.001;state=want
    bal*=1+state*(c[i+1]/c[i]-1);pk=max(pk,bal);mdd=max(mdd,1-bal/pk)
  return round(bal),round(100*mdd),ns
A=('2016-06-01','2019-12-31');B=('2020-01-01','2026-12-31');W=('2016-06-01','2026-12-31')
base=[sim(*A,mode='cash'),sim(*B,mode='cash'),sim(*W,mode='cash')]
print('База S (кэш):',base)
res=[]
for trig,stop,exitm,hold in itertools.product(TRIG,(None,0.05,0.08,0.10,0.15),('нет','пробой 20д макс','MACD>0'),(60,90,120)):
  a=sim2(*A,trig,stop,exitm,hold);b=sim2(*B,trig,stop,exitm,hold)
  ok=a[0]>base[0][0] and b[0]>base[1][0] and a[1]<=base[0][1]+5 and b[1]<=base[1][1]+5
  res.append((ok,min(a[0]/base[0][0],b[0]/base[1][0]),trig,stop,exitm,hold,a,b))
good=[r for r in res if r[0]]
print('вариантов',len(res),'лучше кэша в ОБЕИХ половинах:',len(good))
for r in sorted(res,key=lambda r:-r[1])[:12]:print(' ',('✔' if r[0] else '✘'),round(r[1],2),r[2:])
print('\nСоседство: вход «цена<50д», выход «пробой 20д макс» (устойчиво = хорошо при любых соседних настройках)')
TH=(('2016-06-01','2018-12-31'),('2019-01-01','2022-12-31'),('2023-01-01','2026-12-31'))
bt=[sim(a,b,mode='cash') for a,b in TH];print('  кэш S по третям:',bt)
for hold in (60,90,120):
  for stop in (None,0.08,0.15):
    r=[sim2(a,b,'цена<50д',stop,'пробой 20д макс',hold) for a,b in TH]
    print(f'  окно {hold} стоп {stop}:',r,'лучше кэша в третях:',sum(r[k][0]>bt[k][0] for k in range(3)),'/3')
for trig in ('пробой 20д мин','MACD<0','сразу'):
  r=[sim2(a,b,trig,0.15,'пробой 20д макс',120) for a,b in TH];print(f'  {trig} стоп .15 окно 120:',r,sum(r[k][0]>bt[k][0] for k in range(3)),'/3')
print('  весь период цена<50д .15 120:',sim2(*W,'цена<50д',0.15,'пробой 20д макс',120),' кэш:',base[2])
print('\nИтог кандидата: вход цена<50д, выход пробой 20д макс, стоп 15%, окно 60')
for a,b in (A,B,W):print(' ',a[:4],b[:4],sim2(a,b,'цена<50д',0.15,'пробой 20д макс',60),' кэш90:',sim(a,b,mode='cash'),' кэш60:',sim(a,b,mode='cash',hold=60))
