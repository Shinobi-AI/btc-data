exec(open('sf.py').read().split("print('\\n=== СОБЫТИЯ")[0].replace('print(','(lambda *a,**k:None)('))
import numpy as np
def ev2(mask,side,H=7,cd=7):
    f=c.shift(-1-H)/c.shift(-1)-1
    idx=[];last=None
    for t,v in mask.fillna(False).items():
        if v and (last is None or (t-last).days>cd) and not np.isnan(f.get(t,np.nan)): idx.append(t);last=t
    x=f.loc[idx]*side;return len(x),(x>0).mean(),x.mean()
print('порог цена/ОИ, H=7: SHORT после роста с набором ОИ   |  тот же рост цены БЕЗ условия ОИ (контроль)')
for pt in (0.03,0.05,0.08):
  for ot in (0.03,0.05,0.08):
    a=ev2((r7>pt)&(o7>ot),-1);b=ev2((r7>pt)&(o7.notna()),-1)
    print(f'  цена>{pt:.0%} ОИ>{ot:.0%}: n={a[0]:3d} верно {a[1]:5.1%} ср {a[2]:+.2%}   | контроль n={b[0]:3d} верно {b[1]:5.1%} ср {b[2]:+.2%}')
print('горизонт (цена>5%, ОИ>5%):')
for H in (3,5,7,10,14):
    a=ev2((r7>0.05)&(o7>0.05),-1,H);print(f'  H={H:2d}: n={a[0]} верно {a[1]:.1%} ср {a[2]:+.2%}')
print('зеркало LONG (цена↓, ОИ↑):')
for pt in (0.03,0.05,0.08):
    a=ev2((r7<-pt)&(o7>0.05),1);b=ev2((r7<-pt)&(o7.notna()),1)
    print(f'  цена<−{pt:.0%} ОИ>5%: n={a[0]:3d} верно {a[1]:5.1%} ср {a[2]:+.2%} | контроль n={b[0]} верно {b[1]:.1%} ср {b[2]:+.2%}')
