import pandas as pd,numpy as np,json
exec(open('sf.py').read().split("print('\\n=== СОБЫТИЯ")[0].replace('print(','(lambda *a,**k:None)('))
cm=pd.read_csv(D+'coinmetrics_btc.csv',parse_dates=['date']).set_index('date')
m2=pd.read_csv(D+'binance_metrics_daily.csv',parse_dates=['date']).set_index('date')
fu=pd.read_csv(D+'binance_funding_daily.csv',parse_dates=['date']).set_index('date')
fcol=[k for k in fu.columns][0];f7=pd.to_numeric(fu[fcol],errors='coerce').rolling(7).mean()
mv=pd.to_numeric(cm.CapMVRVCur,errors='coerce')
al=pd.to_numeric(m2.all_ls_accounts,errors='coerce');zal=(al-al.rolling(180).mean())/al.rolling(180).std()
oev=((r7>0.05)&(o7>0.05)).astype(int).rolling(7).max()   # ОИ-сигнал за последние 7 дн.
s7=df.spot_delta_usd.rolling(7).sum();fd7=df.fut_delta_usd.rolling(7).sum()
d=json.load(open('/home/claude/btc-data/build/data.json'))
rows=[]
for acc in ('C','E','D','F'):
  for t in d['replay'][acc]['trades']:
    sd=pd.Timestamp(t['d'])-pd.Timedelta(days=1)
    g=lambda s:(s.get(sd,np.nan) if hasattr(s,'get') else np.nan)
    rows.append(dict(acc=acc,d=t['d'],dir=t['dir'],pnl=t['pnl'],win=t['pnl']>0,
      oi=g(oev),r7=g(r7),o7=g(o7),sp=g(s7),fd=g(fd7),zp=g(zp),mv=g(mv),zal=g(zal),f7=g(f7)))
T=pd.DataFrame(rows)
print('сделок:',T.groupby(['acc','dir']).size().to_dict())
def cmp(name,sub,cond):
    a=sub[cond.fillna(False)];b=sub[~cond.fillna(False)]
    if len(a)<3:print(f'  {name:46s} с условием n={len(a)} — мало');return
    print(f'  {name:46s} с условием n={len(a):2d} побед {a.win.mean():4.0%} итог ${a.pnl.sum():+7.0f} | без n={len(b):2d} побед {b.win.mean():4.0%} итог ${b.pnl.sum():+7.0f}')
for acc in ('C','E','D','F'):
  for dr,nm in ((1,'LONG'),(-1,'SHORT')):
    S=T[(T.acc==acc)&(T.dir==dr)]
    if len(S)<4:continue
    print(f'\n{acc} {nm}: n={len(S)} побед {S.win.mean():.0%} итог ${S.pnl.sum():+.0f}')
    cmp('ОИ-сигнал за 7 дн. (рост на плечах)',S,S.oi>0)
    cmp('ОИ вырос >5% за 7 дн.',S,S.o7>0.05)
    cmp('цена выросла >5% за 7 дн.',S,S.r7>0.05)
    cmp('спот продаёт (дельта 7д<0)',S,S.sp<0)
    cmp('фьючи покупают (дельта 7д>0)',S,S.fd>0)
    cmp('премия Coinbase z<−1',S,S.zp<-1)
    cmp('MVRV<1',S,S.mv<1)
    cmp('толпа в лонгах z>1',S,S.zal>1)
    cmp('фандинг 7д > 0.0003 (перегрев)',S,S.f7>0.0003)
