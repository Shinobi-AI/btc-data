import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
px=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')
m=pd.read_csv(D+'binance_metrics_daily.csv',parse_dates=['date']).set_index('date')
df=px.join(m[['oi_btc']]).dropna(subset=['oi_btc'])
LEV={10:.3,25:.3,50:.25,100:.15}
pos=[]  # [price_liq, side(+1 long liq below / -1 short liq above), btc]
rows=[]
prev=None
for t,r in df.iterrows():
    # 1) ликвидации за день: цена прошла уровень
    pos=[p for p in pos if not ((p[1]>0 and r.low<=p[0]) or (p[1]<0 and r.high>=p[0]))]
    if prev is not None:
        d=r.oi_btc-prev
        if d>0:
            for L,w in LEV.items():
                pos.append([r.close*(1-1/L+0.005),1,d*0.5*w]);pos.append([r.close*(1+1/L-0.005),-1,d*0.5*w])
        elif d<0 and pos:
            tot=sum(p[2] for p in pos);k=max(0,1+d/tot) if tot>0 else 1
            for p in pos:p[2]*=k
    prev=r.oi_btc
    P=r.close
    dn=sum(p[2]/max(0.01,(P-p[0])/P) for p in pos if p[1]>0 and p[0]>P*0.9)
    up=sum(p[2]/max(0.01,(p[0]-P)/P) for p in pos if p[1]<0 and p[0]<P*1.1)
    rows.append((t,up,dn))
S=pd.DataFrame(rows,columns=['date','up','dn']).set_index('date')
c=df.close;H=7
S['fwd']=c.shift(-1-H)/c.shift(-1)-1
S['ratio']=np.log((S.up+1)/(S.dn+1))
S=S.iloc[30:-H-1]
print(f'дней {len(S)}, база рост {(S.fwd>0).mean():.1%}')
for th in (0.3,0.7,1.0):
  for name,mask,side in ((f'сверху ликвидаций шортов больше (log>{th}) → LONG',S.ratio>th,1),(f'снизу ликвидаций лонгов больше (log<−{th}) → SHORT',S.ratio<-th,-1)):
    idx=[];last=None
    for t,v in mask.items():
        if v and (last is None or (t-last).days>7):idx.append(t);last=t
    x=S.loc[idx,'fwd']*side;xd=S.loc[mask,'fwd']*side
    print(f'{name:52s} события n={len(x):3d} верно {(x>0).mean():5.1%} ср {x.mean():+.2%} | все дни n={len(xd)} верно {(xd>0).mean():.1%}')
# «магнит»: какой уровень цена коснётся первым за 14 дн. — ближайший крупный сверху или снизу
print('\nМагнит: ближайший к цене крупный кластер (верх/низ) — его касаются первым?')
