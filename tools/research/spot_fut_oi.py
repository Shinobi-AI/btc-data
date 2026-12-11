import pandas as pd,numpy as np
D='/home/claude/btc-data/data/'
px=pd.read_csv(D+'btc_daily.csv',parse_dates=['date']).set_index('date')
dl=pd.read_csv(D+'delta_binance_daily.csv',parse_dates=['date']).set_index('date')
cb=pd.read_csv(D+'coinbase_daily.csv',parse_dates=['date']).set_index('date')
m=pd.read_csv(D+'binance_metrics_daily.csv',parse_dates=['date']).set_index('date')
df=px.join(dl).join(cb).join(m[['oi_btc','taker_buy_sell_ratio_avg']])
df=df[df.index>='2020-01-01']
c=df.close
H=7
df['fwd']=c.shift(-1-H)/c.shift(-1)-1   # вход на следующем закрытии, держим 7 дн.
df=df[df.index<df.index[-1-H-1]]
base=(df.fwd>0).mean()
print(f'база: рост через {H} дн. в {base:.1%} дней, n={df.fwd.notna().sum()}, средн {df.fwd.mean():+.2%}')
def rep(name,mask,side):
    x=df.loc[mask&df.fwd.notna(),'fwd']*side
    if len(x)<10: print(f'{name:58s} n={len(x)} мало');return
    h1=x[x.index<'2023-07-01'];h2=x[x.index>='2023-07-01']
    print(f'{name:58s} n={len(x):4d} верно {(x>0).mean():5.1%} средн {x.mean():+6.2%} | до 07.23: {(h1>0).mean() if len(h1) else float("nan"):5.1%}({len(h1)}) после: {(h2>0).mean() if len(h2) else float("nan"):5.1%}({len(h2)})')
s7=df.spot_delta_usd.rolling(7).sum();f7=df.fut_delta_usd.rolling(7).sum();r7=c/c.shift(7)-1
print('\n— СПОТ против ФЬЮЧЕРСОВ (дельта Binance за 7 дн.)')
rep('спот покупает, фьючи продают → LONG',(s7>0)&(f7<0),1)
rep('спот продаёт, фьючи покупают → SHORT',(s7<0)&(f7>0),-1)
rep('рост 7д на фьючах без спота (спот<0,фьюч>0,цена↑) → SHORT',(s7<0)&(f7>0)&(r7>0.03),-1)
rep('падение 7д, а спот покупает (спот>0,цена↓) → LONG',(s7>0)&(r7<-0.03),1)
# нормированная разница
ns=s7/df.spot_vol_usd.rolling(7).sum();nf=f7/df.fut_vol_usd.rolling(7).sum();gap=ns-nf
z=(gap-gap.rolling(180).mean())/gap.rolling(180).std()
rep('разрыв спот−фьюч z>+1.5 (спот сильнее) → LONG',z>1.5,1)
rep('разрыв спот−фьюч z<−1.5 (фьючи сильнее) → SHORT',z<-1.5,-1)
print('\n— ПРЕМИЯ COINBASE (закрытие Coinbase / Binance −1)')
pr=(df.close_usd/df.close-1);p7=pr.rolling(7).mean();zp=(p7-p7.rolling(180).mean())/p7.rolling(180).std()
rep('премия 7д z>+1.5 → LONG',zp>1.5,1)
rep('премия 7д z<−1.5 → SHORT',zp<-1.5,-1)
rep('премия 7д z<−1.5 → LONG (наоборот)',zp<-1.5,1)
print('\n— ОТКРЫТЫЙ ИНТЕРЕС + ЦЕНА (Binance, с 12.2021)')
oi=df.oi_btc;o7=oi/oi.shift(7)-1
rep('цена↓ >5% и ОИ↑ >5% (шорты набирают) → LONG',(r7<-0.05)&(o7>0.05),1)
rep('цена↑ >5% и ОИ↑ >5% (лонги набирают) → SHORT',(r7>0.05)&(o7>0.05),-1)
rep('цена↓ >5% и ОИ↓ >5% (лонги вынесло) → LONG',(r7<-0.05)&(o7<-0.05),1)

print('\n=== СОБЫТИЯ (первый день условия, пауза 7 дн.) — честное n без перекрытий ===')
def ev(name,mask,side,cd=7):
    idx=[];last=None
    for t,v in mask.fillna(False).items():
        if v and (last is None or (t-last).days>cd) and not np.isnan(df.fwd.get(t,np.nan)): idx.append(t);last=t
    x=df.loc[idx,'fwd']*side
    if len(x)<6: print(f'{name:50s} n={len(x)} мало');return
    h1=x[x.index<'2023-07-01'];h2=x[x.index>='2023-07-01']
    print(f'{name:50s} n={len(x):3d} верно {(x>0).mean():5.1%} средн {x.mean():+6.2%} медиана {x.median():+6.2%} | до 07.23 {(h1>0).mean() if len(h1) else float("nan"):5.1%}({len(h1)}) после {(h2>0).mean() if len(h2) else float("nan"):5.1%}({len(h2)})')
ev('цена↑>5% и ОИ↑>5% → SHORT',(r7>0.05)&(o7>0.05),-1)
ev('цена↓>5% и ОИ↑>5% → LONG',(r7<-0.05)&(o7>0.05),1)
ev('спот продаёт, фьючи покупают → LONG (наоборот)',(s7<0)&(f7>0),1)
ev('спот покупает, фьючи продают → SHORT (наоборот)',(s7>0)&(f7<0),-1)
ev('премия Coinbase z<−1.5 → LONG',zp<-1.5,1)
ev('разрыв спот−фьюч z>+1.5 → LONG',z>1.5,1)
