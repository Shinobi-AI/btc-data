import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
b=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')['close']
def f(n,lag):
  s=pd.read_csv(D+f'fred_{n}.csv',parse_dates=['date']).set_index('date').iloc[:,0]
  s=pd.to_numeric(s,errors='coerce').dropna()
  return s.reindex(s.index.union(b.index)).ffill().reindex(b.index).shift(lag)
NL=(f('WALCL',2)/1000-f('WTREGEN',2)/1000-f('RRPONTSYD',1).fillna(0))
M2=f('M2SL',45)  # месяц публикуется с задержкой ~4-6 нед
print(f'Чистая ликвидность сейчас: ${NL.iloc[-1]/1000:.2f} трлн; год назад ${NL.iloc[-366]/1000:.2f} трлн')
lb=np.log(b);rng=np.random.default_rng(3)
def ic(sig,L,lag,H,lo=None,hi=None):
  ch=np.log(sig).diff(L).shift(lag);fw=lb.shift(-H)-lb
  d=pd.DataFrame({'c':ch,'f':fw}).dropna()
  if lo:d=d[d.index>=lo]
  if hi:d=d[d.index<hi]
  d=d.iloc[::21];r=d.c.corr(d.f,method='spearman')
  ps=[pd.Series(rng.permutation(d.f.values)).corr(pd.Series(d.c.values),method='spearman') for _ in range(200)]
  return r,(np.abs(ps)>=abs(r)).mean(),len(d)
for nm,S in (('ЧИСТАЯ ЛИКВИДНОСТЬ',NL),('M2',M2)):
  print(f'\n=== {nm}: IC «изменение за окно (со сдвигом-лагом)» ↔ BTC вперёд. Плюс = больше денег → BTC выше ===')
  for H in (30,90,180):
    print(f' горизонт {H} дн.')
    for L in (30,90,180):
      row=[]
      for lag in (0,30,60,90):
        r,p,n=ic(S,L,lag,H);row.append(f'{r:+.2f}{"*" if p<.05 else " "}')
      print(f'   окно {L:3d}: лаг 0/30/60/90 дн.: '+'  '.join(row))
print('\n* p<0.05 (перестановки; окна перекрываются — реальная значимость ниже)')
print('\n=== ПОЛОВИНЫ (окно 90, лаг 0 и 60, горизонт 90) ===')
for nm,S in (('ЧИСТАЯ ЛИКВ.',NL),('M2',M2)):
  for lag in (0,60):
    a=ic(S,90,lag,90,None,'2020-07-01');c=ic(S,90,lag,90,'2020-07-01')
    print(f' {nm} лаг {lag}: 2014–2020 {a[0]:+.2f} (n={a[2]}) | 2020–2026 {c[0]:+.2f} (n={c[2]}) | {"держится" if a[0]*c[0]>0 else "МЕНЯЕТСЯ"}')
print('\n=== РЕЖИМЫ: чистая ликвидность растёт / падает за 90 дн. → BTC через 90 дн. (база: медиана +9%, рост 59%) ===')
ch=np.log(NL).diff(90);fw=b.shift(-90)/b-1;d=pd.DataFrame({'c':ch,'f':fw}).dropna().iloc[::21]
for lo,hi,t in ((None,None,'всё'),(None,'2020-07-01','2014–2020'),('2020-07-01',None,'2020–2026')):
  x=d
  if lo:x=x[x.index>=lo]
  if hi:x=x[x.index<hi]
  u=x[x.c>0].f;w=x[x.c<=0].f
  print(f' {t:10s} растёт: медиана {u.median()*100:+.0f}% рост {(u>0).mean()*100:.0f}% (n={len(u)}) | падает: {w.median()*100:+.0f}% рост {(w>0).mean()*100:.0f}% (n={len(w)})')
print('\n=== СТРУКТУРА как MACD: изменение ликвидности за 90 дн. vs EMA40 ===')
L_=np.log(NL).diff(90).dropna();sig=L_.ewm(span=40,adjust=False).mean();h=L_-sig;s=np.sign(h);cx=s.diff();cx=cx[cx!=0].dropna()
rows=[];last=None
for t,v in cx.items():
  if last is not None and (t-last).days<15:continue
  last=t
  if t+pd.Timedelta(days=90)>b.index[-1]:continue
  rows.append((t,int(np.sign(v)),1 if L_[t]>0 else -1,b.asof(t+pd.Timedelta(days=90))/b.asof(t)-1))
x=pd.DataFrame(rows,columns=['t','d','z','r'])
for dd,dn in ((1,'↑'),(-1,'↓')):
  for zz,zn in ((1,'над 0'),(-1,'под 0')):
    y=x[(x.d==dd)&(x.z==zz)]
    a=y[y.t<'2020-07-01'];c=y[y.t>='2020-07-01']
    print(f' {dn} {zn}: n={len(y):2d} медиана {y.r.median()*100:+4.0f}% рост {(y.r>0).mean()*100:3.0f}% | 2014–20: {(a.r>0).mean()*100 if len(a) else 0:3.0f}% (n={len(a)}) · 2020–26: {(c.r>0).mean()*100 if len(c) else 0:3.0f}% (n={len(c)})')
print('\n=== ЛИКВИДНОСТЬ vs индекс «цены денег» из прошлого теста: что сильнее (горизонт 90) ===')
def z(s):return (s-s.shift(126))/(s-s.shift(126)).std()
P=-(z(f('DFII10',1))+z(np.log(f('DTWEXBGS',1)))+z(f('NFCI',7)))/3
Q=np.log(NL).diff(90)
d=pd.DataFrame({'p':P,'q':Q,'f':lb.shift(-90)-lb}).dropna().iloc[::21]
import numpy.linalg as la
def r2(c):A=np.column_stack([np.ones(len(d))]+[d[k] for k in c]);bt=la.lstsq(A,d.f,rcond=None)[0];return 1-(d.f-A@bt).var()/d.f.var()
print(f' R²: цена денег {r2(["p"]):.3f} | количество денег {r2(["q"]):.3f} | вместе {r2(["p","q"]):.3f} | корр между ними {d.p.corr(d.q):+.2f} | n={len(d)}')
