import json,os,subprocess,shutil,sys
SRC='/home/claude/btc/tools'
D0=json.load(open(SRC+'/data.json'))
def run(cut):
  w=f'/tmp/tr_{cut}';shutil.rmtree(w,ignore_errors=True);os.makedirs(w)
  D=json.loads(json.dumps(D0))
  D['day']=[r for r in D['day'] if r[0]<=cut];D['dayx']=[r for r in D['dayx'] if r[0]<=cut]
  D['etf']=[r for r in D['etf'] if r[0]<=cut]
  for k in list(D):
    if k.startswith('paper') or k=='replay':D.pop(k)
  json.dump(D,open(w+'/data.json','w'))
  shutil.copy(SRC+'/btc_bitstamp_daily_2014_2026.csv',w);shutil.copy(SRC+'/paper.py.txt',w+'/paper.py')
  r=subprocess.run([sys.executable,'paper.py'],cwd=w,capture_output=True,text=True)
  if r.returncode:print(r.stderr[-1500:]);return None
  return json.load(open(w+'/data.json'))['replay']
full=json.load(open(SRC+'/data.json'))['replay']
for cut in ['2024-08-15','2025-03-01','2025-10-10','2026-06-20','2026-11-01']:
  T=run(cut)
  if T is None:break
  out=[]
  for k in ['K','A','C','D','E','F','T2','T3']:
    if k not in T:out.append(k+':нет');continue
    a=[x for x in T[k]['trades']];b=[x for x in full[k]['trades'] if x['xd']<=cut]
    ok=all(x==y for x,y in zip(a,b)) and len(a)==len(b)
    op=T[k]['open'];fo=None
    if op:
      fo=[x for x in full[k]['trades'] if x['d']==op['d']] or ([full[k]['open']] if full[k]['open'] and full[k]['open']['d']==op['d'] else [])
    msg=f"{k}:{'✓' if ok else '✗ '+str(len(a))+'/'+str(len(b))}"
    if op:msg+=f" откр {op['d']} {'✓' if fo else '✗(в полном нет)'}"
    if not ok:
      for x,y in zip(a,b):
        if x!=y:msg+=f" первая разница {x['d']}/{y['d']}";break
    out.append(msg)
  print(cut,' | '.join(out))
