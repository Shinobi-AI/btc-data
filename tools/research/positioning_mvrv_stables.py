import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
px=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')
m=pd.read_csv(D+'binance_metrics_daily.csv',parse_dates=['date']).set_index('date')
cm=pd.read_csv(D+'coinmetrics_btc.csv',parse_dates=['date']).set_index('date')
st=pd.read_csv(D+'stablecoins_total.csv',parse_dates=['date']).set_index('date')
df=px.join(m).join(cm[["CapMVRVCur","AdrActCnt"]]).join(st)
for k in df.columns: df[k]=pd.to_numeric(df[k],errors="coerce")
c=df.close;H=7
F={h:c.shift(-1-h)/c.shift(-1)-1 for h in (7,30)}
def ev(name,mask,side,h=7,cd=7,since='2020-01-01'):
    f=F[h];idx=[];last=None
    for t,v in mask.fillna(False).items():
        if t<pd.Timestamp(since):continue
        if v and (last is None or (t-last).days>cd) and not np.isnan(f.get(t,np.nan)): idx.append(t);last=t
    x=f.loc[idx]*side
    if len(x)<6:print(f'{name:56s} n={len(x)} мало');return
    mid=x.index[len(x)//2];h1=x[x.index<mid];h2=x[x.index>=mid]
    bs=(f[(f.index>=pd.Timestamp(since))&f.notna()]*side>0).mean()
    print(f'{name:56s} n={len(x):3d} верно {(x>0).mean():5.1%} (база {bs:.0%}) ср {x.mean():+6.2%} | половины {(h1>0).mean():.0%}/{(h2>0).mean():.0%}')
z=lambda s,w=180:(s-s.rolling(w).mean())/s.rolling(w).std()
print('— ТОП-ТРЕЙДЕРЫ Binance (позиции лонг/шорт), с 12.2021')
tp=df.top_ls_positions;ta=df.top_ls_accounts;al=df.all_ls_accounts
ev('топ-трейдеры сильно в лонгах (z>1.5) → SHORT',z(tp)>1.5,-1);ev('топ-трейдеры сильно в лонгах (z>1.5) → LONG',z(tp)>1.5,1)
ev('топ-трейдеры сильно в шортах (z<−1.5) → LONG',z(tp)<-1.5,1);ev('топ-трейдеры сильно в шортах (z<−1.5) → SHORT',z(tp)<-1.5,-1)
ev('толпа (все счета) в лонгах z>1.5 → SHORT',z(al)>1.5,-1);ev('толпа в шортах z<−1.5 → LONG',z(al)<-1.5,1)
ev('топы в лонгах, толпа в шортах → LONG',(z(tp)>1)&(z(al)<-1),1);ev('топы в шортах, толпа в лонгах → SHORT',(z(tp)<-1)&(z(al)>1),-1)
print('— TAKER (рыночные покупки/продажи на фьючах)')
tk=df.taker_buy_sell_ratio_avg.rolling(3).mean()
ev('агрессивные покупки z>1.5 → SHORT',z(tk)>1.5,-1);ev('агрессивные покупки z>1.5 → LONG',z(tk)>1.5,1)
ev('агрессивные продажи z<−1.5 → LONG',z(tk)<-1.5,1);ev('агрессивные продажи z<−1.5 → SHORT',z(tk)<-1.5,-1)
print('— СТЕЙБЛКОИНЫ (рост предложения за 30 дн.)')
col=[k for k in st.columns][0];sc=df[col].ffill();g=sc/sc.shift(30)-1
ev('стейблы +3% за 30 дн. → LONG (30 дн.)',g>0.03,1,30,30);ev('стейблы сжимаются (<0) → SHORT (30 дн.)',g<0,-1,30,30)
ev('стейблы +3% за 30 дн. → LONG (7 дн.)',g>0.03,1)
print('— MVRV (цена против средней цены покупки)')
mv=df.CapMVRVCur
ev('MVRV < 1 → LONG (30 дн.)',mv<1,1,30,30,'2014-01-01');ev('MVRV < 1 → LONG (7 дн.)',mv<1,1,7,7,'2014-01-01')
ev('MVRV > 3 → SHORT (30 дн.)',mv>3,-1,30,30,'2014-01-01');ev('MVRV > 3 → SHORT (7 дн.)',mv>3,-1,7,7,'2014-01-01')
print('сейчас: MVRV',round(mv.dropna().iloc[-1],3),'| стейблы 30д',f'{g.dropna().iloc[-1]:+.1%}','| топ-трейдеры z',round(z(tp).dropna().iloc[-1],2),'| толпа z',round(z(al).dropna().iloc[-1],2))
