import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
b=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')['close']
def f(n,lag=1):
  s=pd.read_csv(D+f'fred_{n}.csv',parse_dates=['date']).set_index('date').iloc[:,0]
  return pd.to_numeric(s,errors='coerce').reindex(b.index).ffill().shift(lag)
DFF=f('DFF');D10=f('DGS10');S=f('T10Y2Y');D2=D10-S;RY=f('DFII10');USD=np.log(f('DTWEXBGS'));NF=f('NFCI',7);CL=f('ICSA',7)
z=lambda s:(s-s.shift(126))/(s-s.shift(126)).std()
LIQ=-(z(RY)+z(USD)+z(NF))/3
def ema(s,n):return s.ewm(span=n,adjust=False).mean()
def cross(a,bb):  # +1 a пересекла bb снизу вверх, -1 сверху вниз
  d=(a-bb);s=np.sign(d);c=s.diff()
  return c[c!=0].dropna().apply(np.sign)
def ev(name,cx,cool=60):
  out={1:[],-1:[]};last=None
  for t,v in cx.items():
    if t<b.index[0]+pd.Timedelta(days=200):continue
    if last is not None and (t-last).days<cool:continue
    last=t;out[int(v)].append(t)
  for sg,nm in ((1,'вверх'),(-1,'вниз')):
    ts=out[sg];res=[]
    for H in (30,90,180):
      v=[b.asof(t+pd.Timedelta(days=H))/b.asof(t)-1 for t in ts if t+pd.Timedelta(days=H)<=b.index[-1]]
      res.append(f"{H}д: {np.median(v)*100:+4.0f}% рост {np.mean(np.array(v)>0)*100:3.0f}%" if v else f"{H}д: —")
    print(f"  {name} {nm:5s} n={len(ts):2d} | "+' | '.join(res))
base=[(b.shift(-H)/b-1).dropna() for H in (30,90,180)]
print('БАЗА (любой день): '+' | '.join(f"{H}д: {x.median()*100:+.0f}% рост {(x>0).mean()*100:.0f}%" for H,x in zip((30,90,180),base)))
print('\n1) Доходность 2-летних vs ставка ФРС (2y ниже ставки = рынок ждёт снижения)')
ev('2y пересекает ставку',cross(D2,DFF))
print('\n2) Кривая 10-2 через ноль (выход из инверсии = классический предвестник рецессии)')
ev('10-2 через 0',cross(S,S*0))
print('\n3) Индекс денег: быстрая EMA20 vs медленная EMA100 (как MACD)')
ev('деньги EMA20/100',cross(ema(LIQ,20),ema(LIQ,100)))
print('\n4) Индекс денег через ноль')
ev('деньги через 0',cross(LIQ,LIQ*0))
print('\n5) Пособия: EMA4нед vs EMA26нед (экономика разворачивается)')
ev('пособия 20/130',cross(ema(np.log(CL),20),ema(np.log(CL),130)))
print('\n6) Ставка ФРС vs реальная доходность (политика жёстче/мягче рынка)')
ev('ставка-реальн.',cross(DFF-RY,(DFF-RY).rolling(252).mean()))
print('\nПроверка устойчивости №4 по половинам:')
cx=cross(LIQ,LIQ*0)
for lo,hi in (('2014','2020-07-01'),('2020-07-01','2030')):
  print(' ',lo[:4],'→',hi[:4]);ev('деньги через 0',cx[(cx.index>=lo)&(cx.index<hi)])
