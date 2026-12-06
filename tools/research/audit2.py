import json
D0=json.load(open('/home/claude/btc/tools/data.json'))
def evaluate(g):
  D=json.loads(json.dumps(D0))
  src=open('/home/claude/btc/tools/stress_index.py').read().replace("    bal, trs, st = run_s(d[k0])","    globals()['RUN']=run_s;globals()['DD']=d;globals()['CC']=c;globals()['EV']=ev\n    bal, trs, st = run_s(d[k0])")
  ns=dict(g);exec(compile(src,'x','exec'),ns);ns['build']('/home/claude/btc-data',D)
  run=ns['RUN'];d=ns['DD'];c=ns['CC']
  def at(tr,day):
    b=1000.
    for t in tr:
      if t['xd']<=day:b=t['bal']
      elif t['d']<=day:i=d.index(day);return b*(1+t['dir']*(c[i]/t['e']-1))
    return b
  def stats(a0,a1):
    b,tr,_=run(a0);pk=0;m=0;v=None
    for day in d:
      if day<a0 or day>a1:continue
      v=at(tr,day);pk=max(pk,v);m=max(m,1-v/pk)
    return f'${v/1000:.1f}K/{round(100*m)}%'
  P=(('2016-06-01','2019-12-31'),('2020-01-01','2026-12-31'),('2016-06-01','2026-12-31'),('2016-06-01','2018-12-31'),('2019-01-01','2022-12-31'),('2023-01-01','2026-12-31'))
  return [stats(a,b) for a,b in P],[e[0] for e in ns['EV'] if e[1]=='bear']
for nm,g in (('только 200-дн. ±2% (без стресса)',{'NO_STRESS':True}),('ALFRED: только пособия (L)',{'COMP':'L'}),('ALFRED: только NFCI (N)',{'COMP':'N'}),('ALFRED: N+L',{'COMP':'NL'}),('пересмотренные: только пособия (L)',{'COMP':'L','NO_PIT':True})):
  r,ev=evaluate(g);print(nm,r);print('   ▼:',ev)
import csv
c={r[0]:float(r[4]) for r in csv.reader(open('/home/claude/btc-data/data/btc_daily.csv')) if r[0][:1]=='2'}
print('просто держать:',[round(1000*c['2019-12-31']/c['2016-06-01']),round(1000*c['2026-12-05']/c['2020-01-01']),round(1000*c['2026-12-05']/c['2016-06-01'])])
