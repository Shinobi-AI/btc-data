# Аудит портфеля (13.12.2026, Kairos). Считает ТЕМ ЖЕ движком, что реплей, живой счёт и сайт: build/pf_engine.py.
# Запуск из корня: python3 tools/research/pf_audit.py [build/data.json]
import json,sys,os
sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..','..','build'))
import pf_engine as E
D=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'build/data.json'))
RP=D['replay'];FROM='2024-01-11'
OH={}
for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
FD={k:v for k,v in D['funding']}
SLIP=0.002   # 14.12 (аудит GPT): как в фаворите — paper.py PF_SLIP; раньше здесь было 0 → «как в фаворите» было не как в фаворите
def run(keys,drop=None,**kw):
  src=[(k,[t for t in RP[k]['trades'] if not(drop and drop[0]==k and t['d']==drop[1])]) for k in keys]
  kw.setdefault('slip',SLIP)
  return E.run(src,OH,FD,FROM,**kw)
def line(name,r):
  s=r['stats'];y=s.get('y',{})
  print(f"{name:30} ${r['bal']:6.0f} год {s['cagr']*100:4.0f}%  просадка внутри дня {s['dd_day']*100:4.1f}% (по закр. {s['dd_close']*100:4.1f}%)"
        f"  30дн {s['w30']*100:5.1f}%  сд {s['n']:3} проп {s['skip']:2}  "+' '.join(f"{k} {v*100:+.0f}%" for k,v in y.items()))
combos=[['C','E'],['C','E','T3'],['C','E','O'],['C','E','T3','O']]
print('=== Как в фаворите (≤1,5%, стоп-кран 11%, комиссия, фандинг, проскальзывание стопа 0,2%) ===')
for k in combos:line('+'.join(k),run(k))
print('\n=== Чувствительность к проскальзыванию стопа (C+E+T3+O) ===')
for sl in (0,0.001,0.002,0.003,0.005):line(f'проскальзывание {sl*100:.1f}%',run(combos[-1],slip=sl))
print('\n=== Старое правило: T3 с риском до 2,2% ===')
for k in combos[1:2]+combos[3:]:line('+'.join(k)+' (T3≤2,2%)',run(k,cap=0.0225))
print('\n=== Компоненты по отдельности ===')
for k in ['C','E','T3','O']:
  r=run([k]);dn=r['trades'];w=[t for t in dn if t['pnl']>0];gp=sum(t['pnl'] for t in w);gl=-sum(t['pnl'] for t in dn if t['pnl']<=0)
  top=max(dn,key=lambda t:t['pnl']);line(k,r)
  print(f"{'':30} побед {len(w)}/{len(dn)}  PF {gp/gl if gl else 99:.2f}  лучшая {top['d']} ${top['pnl']:.0f} = {top['pnl']/(r['bal']-1000)*100:.0f}% прибыли")
print('\n=== Без лучшей сделки компонента ===')
base=run(['C','E','T3','O'])
for k in ('T3','O'):
  best=max([t for t in base['trades'] if t['src']==k],key=lambda t:t['pnl'])
  line(f'C+E+T3+O без лучшей {k} {best["d"]}',run(['C','E','T3','O'],drop=(k,best['d'])))
print('\n=== Совместная экспозиция в фаворите ===')
T=base['trades'];both=same=0
for d in sorted(OH):
  if d<FROM:continue
  o=[t for t in T if t['d']<d<=t['xd']]
  if len(o)>=2:both+=1;same+=len({t['dir'] for t in o})==1
print(f'дней с ≥2 позициями {both}, из них в одну сторону {same/both*100:.0f}%')
