import csv,json
D='/home/claude/btc-data/data/';J=json.load(open('/home/claude/btc/tools/data.json'));rows={}
for x in J['hist']+J['dayx']+J['day']:rows.setdefault(x[0],x)
dd=sorted(rows);C={k:rows[k][3] for k in dd};L={k:rows[k][2] for k in dd};ix={k:i for i,k in enumerate(dd)}
def fwd(k,h):
  i=ix.get(k)
  if i is None or i+1+h>=len(dd):return None
  return C[dd[i+1+h]]/C[dd[i+1]]-1
def crash(k,h=30):
  i=ix.get(k)
  if i is None or i+1+h>=len(dd):return None
  return int(min(L[dd[j]] for j in range(i+2,i+2+h))/C[dd[i+1]]-1<=-0.15)
med=lambda z:sorted(z)[len(z)//2]
def test(name,ser,halves,expanding=True):
  print('\n=== '+name)
  ks=sorted(ser);hist=[]
  rk={}
  import bisect
  for k in ks:   # доля прошлых значений (без заглядывания), история ≥ 180 дн.
    v=ser[k]
    if len(hist)>=180:rk[k]=bisect.bisect_right(hist,v)/len(hist)
    bisect.insort(hist,v)
  for a0,a1 in halves:
    kk=[k for k in rk if a0<=k<=a1]
    b30=[fwd(k,30) for k in kk if fwd(k,30) is not None];bc=[crash(k) for k in kk if crash(k) is not None]
    if not b30:continue
    print(f'  {a0[:4]}–{a1[:4]} база: 30д {med(b30)*100:+.1f}% · обвал≥15%/30д {100*sum(bc)/len(bc):.0f}%')
    for g,f in (('низ 15%',lambda r:r<=.15),('середина',lambda r:.15<r<.85),('верх 15%',lambda r:r>=.85)):
      q=[k for k in kk if f(rk[k])];r30=[fwd(k,30) for k in q if fwd(k,30) is not None];cr=[crash(k) for k in q if crash(k) is not None]
      if r30:print(f'    {g:9} n={len(r30):4}  30д {med(r30)*100:+.1f}%  обвал {100*sum(cr)/len(cr):.0f}%')
  k=ks[-1];print('  сейчас',k,round(ser[k],4),'ранг',round(rk.get(k,0),2))
def fl(x):
  try:return float(str(x).strip('"'))
  except:return None
m={r['date']:{k:fl(v) for k,v in r.items() if k!='date'} for r in csv.DictReader(open(D+'binance_metrics_daily.csv'))}
H2=(('2022-06-01','2024-03-31'),('2024-04-01','2026-12-05'))
oi={k:v['oi_usd'] for k,v in m.items() if v['oi_usd']}
ks=sorted(oi);oi30={ks[i]:oi[ks[i]]/oi[ks[i-30]]-1 for i in range(30,len(ks))}
test('Открытый интерес Binance: изменение за 30 дн. (рост плеча)',oi30,H2)
oimc={k:oi[k]/(C[k]*19.5e6) for k in oi if k in C}
test('Открытый интерес / капитализация (уровень плеча)',oimc,H2)
test('Топ-трейдеры: лонг/шорт по позициям',{k:v['top_ls_positions'] for k,v in m.items() if v['top_ls_positions']},H2)
test('Толпа: лонг/шорт по счетам',{k:v['all_ls_accounts'] for k,v in m.items() if v['all_ls_accounts']},H2)
fr={r['date']:float(r['funding_day']) for r in csv.DictReader(open(D+'binance_funding_daily.csv'))};ks=sorted(fr)
fr7={ks[i]:sum(fr[ks[j]] for j in range(i-6,i+1)) for i in range(6,len(ks))}
test('Фандинг Binance, сумма 7 дн.',fr7,(('2020-06-01','2022-12-31'),('2023-01-01','2026-12-05')))
cb={r['date']:float(r['close_usd']) for r in csv.DictReader(open(D+'coinbase_daily.csv'))}
dl={r['date']:r for r in csv.DictReader(open(D+'delta_binance_daily.csv'))}
# цена Binance: дневное закрытие нет в файле дельты; берём Bitstamp-ряд как «мир» (обе в USD-подобных)
prem={k:cb[k]/C[k]-1 for k in cb if k in C and k>='2016-01-01'};ks=sorted(prem)
prem7={ks[i]:sum(prem[ks[j]] for j in range(i-6,i+1))/7 for i in range(6,len(ks))}
test('Премия Coinbase к Bitstamp, среднее 7 дн. (спрос США)',prem7,(('2017-01-01','2020-12-31'),('2021-01-01','2026-12-05')))
