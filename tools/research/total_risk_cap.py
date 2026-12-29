# 29.12.2026 (301): ЛИМИТ ОБЩЕГО ОТКРЫТОГО РИСКА РОБОТА (аудит GPT №2: «3 × 1,5% = 4,5% — нужен общий потолок»).
# Бэктест — проверка, а не внедрение (З1/З6: правила робота не меняются до 10–15 живых сделок).
# Движок тот же — build/pf_engine.py. Потолок общего риска 3% при риске 1,5% на сделку = не больше 2 позиций (maxpos=2).
# Плюс: сколько дней история реально держала 3 позиции и сколько из них — в одну сторону (связанный риск на одном BTC).
# Запуск из корня: python3 tools/research/total_risk_cap.py
import json,os,sys
R=os.path.join(os.path.dirname(__file__),'..','..');sys.path.insert(0,os.path.join(R,'build'))
import pf_engine as E
D=json.load(open(os.path.join(R,'build','data.json'),encoding='utf-8'))
RP=D['replay'];FROM='2024-01-11'
OH={}
for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
FD={k:v for k,v in D['funding']}
src=[(k,RP[k]['trades']) for k in ['C','E','T3','O']]
for mp in (3,2,1):
  r=E.run(src,OH,FD,FROM,maxpos=mp,slip=0.002);s=r['stats']
  print(f"позиций ≤{mp} (общий риск ≤{mp*1.5:.1f}%): ${r['bal']:.0f} {(r['bal']/1000-1)*100:+.0f}%  просадка внутри дня {s['dd_day']*100:.1f}%"
        f"  худшие 30 дн {s['w30']*100:.1f}%  сделок {s['n']} пропусков {s['skip']}")
T=E.run(src,OH,FD,FROM,slip=0.002)['trades'];n=n2=n2s=n3=n3s=mx=0
for d in sorted(OH):
  if d<FROM:continue
  n+=1;o=[t for t in T if t['d']<=d<t['xd']]
  if len(o)>=2:n2+=1;n2s+=len({t['dir'] for t in o})==1
  if len(o)==3:n3+=1;n3s+=len({t['dir'] for t in o})==1
  mx=max([mx]+[sum(1 for t in o if t['dir']==k) for k in (1,-1)])
print(f'дней {n}: с ≥2 позициями {n2} (в одну сторону {n2s}), с 3 позициями {n3} (все в одну сторону {n3s}); максимум в одну сторону — {mx}')
