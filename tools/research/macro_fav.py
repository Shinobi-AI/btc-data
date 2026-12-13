import json,pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
k=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date');b=k.close
def f(n,lag=1):
  s=pd.read_csv(D+f'fred_{n}.csv',parse_dates=['date']).set_index('date').iloc[:,0];s=pd.to_numeric(s,errors='coerce').dropna()
  return s.reindex(s.index.union(b.index)).ffill().reindex(b.index).shift(lag)
z=lambda s:(s-s.shift(126))/(s-s.shift(126)).std()
P=-(z(f('DFII10'))+z(np.log(f('DTWEXBGS')))+z(f('NFCI',7)))/3
NL=f('WALCL',2)/1000-f('WTREGEN',2)/1000-f('RRPONTSYD').fillna(0);Q=np.log(NL).diff(90)
S=P.ewm(span=40,adjust=False).mean();h=np.sign(P-S);cx=h.diff();cx=cx[cx!=0].dropna()
# тип пересечения: bull = ↓ над 0 (откат в хорошей среде, 82–88%) или ↑ под 0; bear = ↑ над 0 (перегрев) или ↓ под 0
X=[(t,int(np.sign(v)),1 if P[t]>0 else -1) for t,v in cx.items()]
def last_cross(d,N):
  c=[x for x in X if d-pd.Timedelta(days=N)<=x[0]<=d]
  return c[-1] if c else None
def kind(c):
  if c is None:return 0
  t,dr,zn=c
  if dr==-1 and zn==1:return 1    # откат над нулём — бычье
  if dr==1 and zn==1:return -1    # перегрев — медвежье
  if dr==-1 and zn==-1:return -1  # дорожают глубже — медвежье
  return 0                        # ↑ под нулём — нейтрально
rp=json.load(open('/home/claude/btc-data/build/data.json'))['replay']
rows=[]
for acc in ('C','E','D','F'):
  for t in rp.get(acc,{}).get('trades',[]):
    d=pd.Timestamp(t['d']);dr=t['dir']
    if pd.isna(P.asof(d)):continue
    wind=1 if (P.asof(d)>0 and (pd.isna(Q.asof(d)) or Q.asof(d)>-0.01)) else (-1 if (P.asof(d)<0 and (pd.isna(Q.asof(d)) or Q.asof(d)<0.01)) else 0)
    row=dict(acc=acc,dir=dr,win=t['pnl']>0,pnl=t['pnl'],wind=wind*dr)
    for N in (30,60,90):row[f'x{N}']=kind(last_cross(d,N))*dr
    rows.append(row)
df=pd.DataFrame(rows)
def g(x):return f"n={len(x):2d} побед {x.win.mean()*100:3.0f}% ср.{x.pnl.mean():+5.0f}$" if len(x) else 'n= 0'
for grp,sel in (('ФАВОРИТ C+E',df.acc.isin(['C','E'])),('ВСЕ СЧЕТА C+E+D+F',df.acc.notna())):
  x=df[sel];print(f'\n===== {grp}: всего {g(x)}')
  print(' ветер (по ходу сделки):  попутный '+g(x[x.wind==1])+' | смешанный '+g(x[x.wind==0])+' | встречный '+g(x[x.wind==-1]))
  for N in (30,60,90):
    print(f' пересечение за {N} дн. до входа: попутное '+g(x[x[f"x{N}"]==1])+' | нет/нейтр. '+g(x[x[f"x{N}"]==0])+' | встречное '+g(x[x[f"x{N}"]==-1]))
print('\n=== УСТОЙЧИВОСТЬ (пересечение за 60 дн.) ===')
dates=[]
for acc in ('C','E','D','F'):
  for t in rp.get(acc,{}).get('trades',[]):
    if not pd.isna(P.asof(pd.Timestamp(t['d']))):dates.append(t['d'])
df['d']=dates
for grp,sel in (('C+E',df.acc.isin(['C','E'])),('все',df.acc.notna())):
  x=df[sel]
  for a in (['C'],['E'],['D'],['F']) if grp=='все' else ():
    y=x[x.acc.isin(a)];print(f' {a[0]}: попутное '+g(y[y.x60==1])+' | остальные '+g(y[y.x60!=1]))
  for lo,hi in (('2014','2021-01-01'),('2021-01-01','2030')):
    y=x[(x.d>=lo)&(x.d<hi)];print(f' {grp} {lo[:4]}–{hi[:4]}: попутное '+g(y[y.x60==1])+' | остальные '+g(y[y.x60!=1]))
  rng=np.random.default_rng(1);k_=(x.x60==1).sum();obs=x[x.x60==1].win.mean()
  sims=[x.win.sample(k_,random_state=int(rng.integers(1e9))).mean() for _ in range(5000)]
  print(f' {grp}: случайно выбрать {k_} сделок с победами ≥{obs*100:.0f}% — вероятность {np.mean(np.array(sims)>=obs)*100:.1f}%')
