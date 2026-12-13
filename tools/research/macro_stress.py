import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
b=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')['close']
def f(n):
  s=pd.read_csv(D+f'fred_{n}.csv',parse_dates=['date']).set_index('date').iloc[:,0]
  return pd.to_numeric(s,errors='coerce').reindex(b.index).ffill()
R=f('DFF');RY=f('DFII10');USD=np.log(f('DTWEXBGS'));NF=f('NFCI');CL=np.log(f('ICSA'));Y2=f('T10Y2Y')
X={'ставка':R,'реальн.доходн.':RY,'доллар':USD,'NFCI':NF,'пособия':CL,'кривая 10-2':Y2}
rng=np.random.default_rng(7)
def test(sig,H,L,lo=None,hi=None,step=21):
  ch=sig-sig.shift(L); fw=np.log(b.shift(-H)/b)
  df=pd.DataFrame({'c':ch,'f':fw}).dropna()
  if lo: df=df[df.index>=lo]
  if hi: df=df[df.index<hi]
  df=df.iloc[::step]
  if len(df)<20: return None
  ic=df.c.corr(df.f,method='spearman')
  # permutation p (block-free, conservative-ish due to sampling step)
  ps=[pd.Series(rng.permutation(df.f.values)).corr(pd.Series(df.c.values),method='spearman') for _ in range(300)]
  p=(np.abs(ps)>=abs(ic)).mean()
  return ic,p,len(df)
print('IC = ранговая корреляция «изменение показателя за L» ↔ «доход BTC за H вперёд». Минус = показатель растёт → BTC хуже.')
print('Шаг выборки 21 день (месяц) — чтобы не считать одно и то же много раз.\n')
for H in (21,63,126,252):
  print(f'--- горизонт {H} дн.')
  for k,s in X.items():
    row=[]
    for L in (21,63,126,252):
      r=test(s,H,L); row.append(f'{r[0]:+.2f}{"*" if r[1]<.05 else " "}' if r else '  n/a ')
    print(f'{k:16s} окно 1м/3м/6м/12м: '+'  '.join(row))
print('\n* = p<0.05 по перестановкам (но окна перекрываются — реальная значимость ниже)')
print('\n=== ПОЛОВИНЫ ИСТОРИИ (H=126, L=126) ===')
for k,s in X.items():
  a=test(s,126,126,None,'2020-07-01');c=test(s,126,126,'2020-07-01',None)
  print(f'{k:16s} 2014–2020: {a[0]:+.2f} (n={a[2]})   2020–2026: {c[0]:+.2f} (n={c[2]})   {"знак ДЕРЖИТСЯ" if a[0]*c[0]>0 else "знак МЕНЯЕТСЯ"}')
print('\n=== ДОБАВЛЯЕТ ЛИ МАКРО ЧТО-ТО К ТРЕНДУ САМОГО BTC? (H=126) ===')
mom=np.log(b/b.shift(126));fw=np.log(b.shift(-126)/b)
liq=-(( (RY-RY.shift(126))/ (RY-RY.shift(126)).std()) + ((USD-USD.shift(126))/(USD-USD.shift(126)).std()) + ((NF-NF.shift(126))/(NF-NF.shift(126)).std()))/3
df=pd.DataFrame({'m':mom,'l':liq,'f':fw}).dropna().iloc[::21]
import numpy.linalg as la
def r2(cols):
  A=np.column_stack([np.ones(len(df))]+[df[c] for c in cols]);bt=la.lstsq(A,df.f,rcond=None)[0];e=df.f-A@bt;return 1-e.var()/df.f.var()
print(f'R² только тренд BTC: {r2(["m"]):.3f} | только индекс денег: {r2(["l"]):.3f} | оба: {r2(["m","l"]):.3f} | n={len(df)}')
print(f'корр тренда и индекса денег: {df.m.corr(df.l):+.2f}')
print('\n=== ИНДЕКС ДЕНЕГ: режимы (H=126) ===')
for name,lo,hi in (('всё',None,None),('2014–2020',None,'2020-07-01'),('2020–2026','2020-07-01',None)):
  d=pd.DataFrame({'l':liq,'f':np.exp(fw)-1}).dropna()
  if lo:d=d[d.index>=lo]
  if hi:d=d[d.index<hi]
  d=d.iloc[::21]
  u=d[d.l>0].f;w=d[d.l<=0].f
  print(f'{name:10s} деньги дешевеют: медиана {u.median()*100:+.0f}% рост в {(u>0).mean()*100:.0f}% (n={len(u)}) | дорожают: {w.median()*100:+.0f}% рост в {(w>0).mean()*100:.0f}% (n={len(w)})')
print('\n=== АЛЬТЕРНАТИВА: УРОВЕНЬ, а не изменение (H=126) ===')
for k,s in X.items():
  z=(s-s.rolling(756,min_periods=252).mean())/s.rolling(756,min_periods=252).std()
  d=pd.DataFrame({'z':z,'f':fw}).dropna().iloc[::21]
  print(f'{k:16s} IC уровня (z за 3 года): {d.z.corr(d.f,method="spearman"):+.2f} n={len(d)}')
print('\n=== ВОКРУГ РЕШЕНИЙ ФРС: BTC через 30/90 дней после повышения / снижения / паузы ===')
r=R.resample('D').last().ffill()
chg=R.diff().fillna(0); ev=chg[chg.abs()>=0.2]
# группируем по датам (одно решение = первое изменение после 20 дней тишины)
evs=[];last=None
for t,v in ev.items():
  if last is None or (t-last).days>20: evs.append((t,np.sign(v)))
  last=t
for sgn,nm in ((1,'повышение'),(-1,'снижение')):
  ts=[t for t,s in evs if s==sgn]
  for H in (30,90):
    vals=[b.asof(t+pd.Timedelta(days=H))/b.asof(t)-1 for t in ts if t+pd.Timedelta(days=H)<=b.index[-1] and t>=b.index[0]]
    if vals: print(f'{nm:10s} n={len(vals):2d}  через {H} дн.: медиана {np.median(vals)*100:+.0f}%, рост в {np.mean(np.array(vals)>0)*100:.0f}%')
