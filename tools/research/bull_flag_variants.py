import pandas as pd,numpy as np
d=pd.read_csv('/home/claude/btc-data/data/btc_daily.csv',parse_dates=['date']).set_index('date');d=d['2015-01-01':]
H,L,C=d.high.values,d.low.values,d.close.values;N=len(d);T=d.index
def fwd(i,h):
    j=i+1+h;return C[j]/C[i+1]-1 if j<N else np.nan
for pole_min in (0.10,0.15,0.20):
  for rng in (0.08,0.10,0.12):
    ev=[];last=-99
    for i in range(25,N):
        if i-last<=10:continue
        for w in range(5,16):
            s=i-w
            if C[s]/C[s-10]-1<pole_min:continue
            hi=H[s:i].max();lo=L[s:i].min()
            if hi/lo-1>rng:continue
            if C[i]>hi:ev.append(i);last=i;break
    x=np.array([fwd(i,14) for i in ev]);x=x[~np.isnan(x)]
    print(f'древко ≥{pole_min:.0%} боковик ≤{rng:.0%}: n={len(x):2d} рост через 14д {np.mean(x>0):.0%} ср {np.mean(x):+.1%}')
