# Спот против фьючерсов (Binance, агрессия покупателей/продавцов) — честно: состояние по закрытию дня i, результат от закрытия i+1
import csv,json
D='/home/claude/btc-data/data/'
dl={}
for r in csv.DictReader(open(D+'delta_binance_daily.csv')):
  try:dl[r['date']]=(float(r['spot_delta_usd']),float(r['spot_vol_usd']),float(r['fut_delta_usd']),float(r['fut_vol_usd']))
  except:pass
J=json.load(open('/home/claude/btc/tools/data.json'));rows={}
for x in J['hist']+J['dayx']+J['day']:rows.setdefault(x[0],x)
d=sorted(k for k in rows if k in dl);c=[rows[k][3] for k in d];n=len(d)
def st(i,k=3):
  s=sum(dl[d[j]][0] for j in range(i-k+1,i+1))/sum(dl[d[j]][1] for j in range(i-k+1,i+1))
  f=sum(dl[d[j]][2] for j in range(i-k+1,i+1))/sum(dl[d[j]][3] for j in range(i-k+1,i+1))
  return ('спот+' if s>0 else 'спот−')+' '+('фьюч+' if f>0 else 'фьюч−')
med=lambda z:sorted(z)[len(z)//2]
for k in (1,3,7):
  print(f'\nокно {k} дн. · 7 дней вперёд от СЛЕДУЮЩЕГО закрытия: медиана %, доля роста, n')
  for a0,a1 in (('2019-09-10','2022-12-31'),('2023-01-01','2026-12-05')):
    ii=[i for i in range(k,n-8) if a0<=d[i]<=a1]
    base=[c[i+8]/c[i+1]-1 for i in ii]
    out={}
    for i in ii:out.setdefault(st(i,k),[]).append(c[i+8]/c[i+1]-1)
    print(f'  {a0[:4]}–{a1[:4]} база: {med(base)*100:+.2f}% рост {100*sum(r>0 for r in base)/len(base):.0f}%')
    for g in sorted(out):r=out[g];print(f'    {g:12} {med(r)*100:+.2f}%  рост {100*sum(x>0 for x in r)/len(r):.0f}%  n={len(r)}')
i=n-1;print('\nсейчас (',d[i],'):',st(i,3))
