import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
b=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')['close']
def f(n,lag=1):
  s=pd.read_csv(D+f'fred_{n}.csv',parse_dates=['date']).set_index('date').iloc[:,0];s=pd.to_numeric(s,errors='coerce').dropna()
  return s.reindex(s.index.union(b.index)).ffill().reindex(b.index).shift(lag)
z=lambda s:(s-s.shift(126))/(s-s.shift(126)).std()
P=(-(z(f('DFII10'))+z(np.log(f('DTWEXBGS')))+z(f('NFCI',7)))/3).dropna()
E=lambda s,n:s.ewm(span=n,adjust=False).mean()
def run(fast,slow,minp=0.3,cool=15,name=''):
  a=E(P,fast) if fast>1 else P;s=E(P,slow);sg=np.sign(a-s);cx=sg.diff();cx=cx[cx!=0].dropna()
  out=[];last=None;pz=None;n=0
  for t,v in cx.items():
    if abs(a[t])<minp: continue
    if last is not None and (t-last).days<cool: continue
    last=t;zone=1 if a[t]>0 else -1;n=n+1 if zone==pz else 1;pz=zone;d=int(np.sign(v))
    kind=1 if (d==-1 and zone==1) else (-1 if ((d==1 and zone==1) or (d==-1 and zone==-1)) else 0)
    t90=t+pd.Timedelta(days=90);t60=t+pd.Timedelta(days=60)
    if t90>b.index[-1] or kind==0: continue
    r=b.asof(t90)/b.asof(t)-1;cp=P.asof(t60)-P[t]   # куда пошла сама кривая за 60 дн.
    out.append(dict(t=t,kind=kind,d=d,n=n,hit=(r>0)==(kind>0),curve=(np.sign(cp)==d)))
  o=pd.DataFrame(out)
  if not len(o):return
  f1=o[o.n==1];h1=o[o.t>='2020-07-01'];h0=o[o.t<'2020-07-01']
  print(f"{name:22s} стрелок {len(o):3d} ({len(o)/13:.1f}/год) | BTC угадано {o.hit.mean()*100:3.0f}% | 1-я в зоне {f1.hit.mean()*100:3.0f}% (n={len(f1)}) | кривая продолжила {o.curve.mean()*100:3.0f}% | половины BTC {h0.hit.mean()*100:.0f}%/{h1.hit.mean()*100:.0f}%")
print('База: BTC растёт за 90 дн. в ~59% случаев.\n')
run(1,40,name='сейчас: кривая/EMA40')
for fa,sl in ((5,40),(10,40),(10,60),(20,60),(20,100),(30,120)):
  run(fa,sl,name=f'EMA{fa}/EMA{sl} (как MACD)')
for mp in (0.5,0.7):
  run(10,40,minp=mp,name=f'EMA10/40, |уровень|≥{mp}')
for cl in (45,90):
  run(10,40,cool=cl,name=f'EMA10/40, пауза {cl} дн.')
