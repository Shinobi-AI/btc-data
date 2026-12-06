import json,sys
sys.path.insert(0,'/home/claude/btc/tools');import stress_index as SI
D0=json.load(open('/home/claude/btc/tools/data.json'))
def run(cut):
  D=json.loads(json.dumps(D0))
  for k in ('hist','dayx','day'):D[k]=[r for r in D.get(k) or [] if r[0]<=cut]
  SI.build('/home/claude/btc-data',D);return D['replay']
F=run('9999')
for k in ('S','S2'):
  print(k,'полный',F[k]['bal'],len(F[k]['trades']),'шорт-стопы в записи:',sorted({round(t['stp']/t['e'],2) for t in F[k]['trades'] if t['dir']<0}))
for cut in ['2018-03-01','2019-11-20','2021-07-01','2022-09-15','2024-08-01','2026-01-10','2026-11-20']:
  T=run(cut);m=[]
  for k in ('S','S2'):
    a=[t for t in T[k]['trades'] if 'ещё в позиции' not in t['how']];b=[t for t in F[k]['trades'] if t['xd']<=cut]
    m.append(f"{k}:{'✓' if a==b else '✗ '+str(len(a))+'/'+str(len(b))}")
  print(cut,' '.join(m))
