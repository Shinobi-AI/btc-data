import pandas as pd,numpy as np
d=pd.read_csv('/home/claude/btc-data/data/btc_daily.csv',parse_dates=['date']).set_index('date');d=d['2015-01-01':]
o,h,l,c=d.open,d.high,d.low,d.close
o1,h1,l1,c1=o.shift(1),h.shift(1),l.shift(1),c.shift(1)
F={H:c.shift(-1-H)/c.shift(-1)-1 for H in (3,7,14)}   # вход на СЛЕДУЮЩЕМ закрытии
def run(th,ratio):
    b1=(c1-o1)/o1;b2=(c-o)/o
    pair=(b1.abs()>th)&(b2.abs()>th)&(np.sign(b1)!=np.sign(b2))&(b2.abs()>=ratio*b1.abs())  # «ножницы»: две сильные свечи навстречу
    # определение 1 — по длине свечей с тенями: какая длиннее, туда и ставка
    r1=h1-l1;r2=h-l;bull_first=b1>0
    dir_len=np.where(r1>r2,np.where(bull_first,1,-1),np.where(bull_first,-1,1))
    # определение 2 — куда торчат тени пары: выступ сверху (над телами) против выступа снизу
    top=pd.concat([o,c,o1,c1],axis=1).max(axis=1);bot=pd.concat([o,c,o1,c1],axis=1).min(axis=1)
    up=pd.concat([h,h1],axis=1).max(axis=1)-top;dn=bot-pd.concat([l,l1],axis=1).min(axis=1)
    dir_wick=np.where(up>dn,1,-1)
    out=[]
    for name,DIR in (('длиннее свеча',dir_len),('выступ теней',dir_wick)):
        Ds=pd.Series(DIR,index=d.index)
        for side in (1,-1):
            m=pair&(Ds==side)
            # события без перекрытий: пауза 5 дн.
            idx=[];last=None
            for t,v in m.items():
                if v and (last is None or (t-last).days>5) and not np.isnan(F[7].get(t,np.nan)):idx.append(t);last=t
            row=[f'ножницы >{th:.0%} {name:14s} → {"LONG " if side>0 else "SHORT"}',len(idx)]
            for H in (3,7,14):
                x=F[H].loc[idx]*side;base=(F[H].dropna()*side>0).mean()
                row.append(f'H{H}: {(x>0).mean():.0%} (база {base:.0%}) ср {x.mean():+.1%}')
            mid=pd.Timestamp('2021-01-01');x7=F[7].loc[idx]*side
            row.append(f'| до/после 2021: {(x7[x7.index<mid]>0).mean():.0%}/{(x7[x7.index>=mid]>0).mean():.0%}')
            print(row[0],f'n={row[1]:3d}',' · '.join(row[2:5]),row[5])
for th in (0.03,0.05):
    run(th,0.7);print()
