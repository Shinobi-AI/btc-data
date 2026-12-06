import json,csv
D=json.load(open('/home/claude/btc/tools/data.json'));R=D['replay']
rows={r[0]:(r[1],r[2],r[3]) for r in D['hist']}
for r in csv.reader(open('/home/claude/btc-data/data/btc_daily.csv')):
  if r[0][:1]=='2' and r[0]>='2024-01-01' and r[0]<'2026-12-06':rows[r[0]]=(float(r[2]),float(r[3]),float(r[4]))
days=sorted(rows);ix={d:i for i,d in enumerate(days)}
H=[rows[d][0] for d in days];L=[rows[d][1] for d in days];Cc=[rows[d][2] for d in days]
for k in ['K','A','C','D','F','T2','T3']:
  bad=[];hold=None
  for t in R[k]['trades']:
    i=ix[t['d']];e=t['e'];dr=t['dir']
    s=e*(1-dr*0.05) if k in('T2','T3') else t['stp'];add=None;ex=None
    hd=14 if k!='D' or '10' not in t['how'] else 10
    lim=int(t['how'].split()[0]) if t['how'].endswith('дн.') else None
    for j in range(i+1,min(len(days),i+15)):
      if (dr>0 and L[j]<=s) or (dr<0 and H[j]>=s):ex=(days[j],'стоп');break
      if k in('T2','T3') and add is None and dr*(Cc[j]/e-1)>0.10:add=1;s=e
      if lim and j==i+lim:ex=(days[j],'время');break
    if ex is None:continue
    got=(t['xd'],'стоп' if t['how'] in('стоп','безубыток') else 'время')
    if got!=ex:bad.append((t['d'],t['dir'],e,'реплей',got,'проверка',ex))
  print(k,'расхождений',len(bad));[print('   ',b) for b in bad[:6]]
