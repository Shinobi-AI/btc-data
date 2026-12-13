import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
b=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')['close']
def f(n,lag=1):
  s=pd.read_csv(D+f'fred_{n}.csv',parse_dates=['date']).set_index('date').iloc[:,0]
  return pd.to_numeric(s,errors='coerce').reindex(b.index).ffill().shift(lag)
RY=f('DFII10');USD=np.log(f('DTWEXBGS'));NF=f('NFCI',7)
z=lambda s:(s-s.shift(126))/(s-s.shift(126)).std()
L=(-(z(RY)+z(USD)+z(NF))/3).dropna()
for SP in (20,40):
  sig=L.ewm(span=SP,adjust=False).mean();h=L-sig
  s=np.sign(h);cx=s.diff();cx=cx[cx!=0].dropna()
  rows=[];last=None;cnt=0;zone_prev=None
  for t,v in cx.items():
    zone=1 if L[t]>0 else -1
    if zone!=zone_prev: cnt=0
    zone_prev=zone;cnt+=1
    ang=abs(h[t]-h.asof(t-pd.Timedelta(days=10)))
    if last is not None and (t-last).days<15: continue
    last=t
    out={H:(b.asof(t+pd.Timedelta(days=H))/b.asof(t)-1) if t+pd.Timedelta(days=H)<=b.index[-1] else np.nan for H in (30,90)}
    rows.append(dict(t=t,dir=int(np.sign(v)),zone=zone,dist=abs(L[t]),ang=ang,cnt=cnt,r30=out[30],r90=out[90]))
  df=pd.DataFrame(rows).dropna()
  print(f'\n===== Индекс денег vs сигнальная EMA{SP}: пересечений {len(df)} (BTC база: 30д рост 57%, 90д 59%) =====')
  g=lambda x:f"n={len(x):2d} 30д {x.r30.median()*100:+4.0f}%/{(x.r30>0).mean()*100:3.0f}% · 90д {x.r90.median()*100:+4.0f}%/{(x.r90>0).mean()*100:3.0f}%" if len(x) else 'n=0'
  for d_,dn in ((1,'↑ вверх'),(-1,'↓ вниз')):
    for zn,zz in ((1,'над нулём'),(-1,'под нулём')):
      print(f' {dn} {zz:9s}: '+g(df[(df.dir==d_)&(df.zone==zn)]))
  md=df.dist.median();ma=df.ang.median()
  print(' по удалённости от нуля:  далеко '+g(df[df.dist>md])+' | близко '+g(df[df.dist<=md]))
  print(' по углу:                 крутой  '+g(df[df.ang>ma])+' | пологий '+g(df[df.ang<=ma]))
  print(' по счёту в зоне:         1-е     '+g(df[df.cnt==1])+' | 3-е+ '+g(df[df.cnt>=3]))
  for d_,dn in ((1,'↑'),(-1,'↓')):
    x=df[df.dir==d_];print(f' {dn} крутой угол: '+g(x[x.ang>ma])+f' | {dn} пологий: '+g(x[x.ang<=ma]))
