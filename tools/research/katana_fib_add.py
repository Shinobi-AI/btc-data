# 27.12.2026 (251): ГДЕ ДОЛИВАТЬ (КАТАНА) ПО ФИБОНАЧЧИ — проверка на сделках робота. Бэктест — проверка, а не внедрение.
# Вопрос Shinobi_Di: «изучи, как работает Фибоначчи, чтобы оптимально, где можно доливать». Классика: в аптренде сетка от
# минимума волны к максимуму, уровни = максимум − (максимум − минимум) × доля (23,6/38,2/50/61,8/78,6%); для шорта — зеркально.
# Сделки — 96 сделок портфеля робота (data.json replay/PF, 2024-01 → 2026-12), свечи — дневные. Долив — лимитный ордер на уровне,
# объём такой, чтобы риск всей позиции = 2% (база 1,5% → долив добавляет 0,5% до стопа). Свеча, где задет и уровень, и стоп, —
# долив исполнен, потом стоп (худший случай). Результат долива — в R (R = риск базовой сделки до стопа). Сравнение со «случайными»
# долями (0,30/0,45/0,55/0,70) — есть ли у Фибоначчи особая сила. Варианты сетки: A — волна 20 дней до входа; B — путь вход→стоп.
import json,os,statistics as st
R=os.path.join(os.path.dirname(__file__),'..','..')
D=json.load(open(os.path.join(R,'build','data.json'),encoding='utf-8'))
OH={}
for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
days=sorted(OH)
T=[t for t in D['replay']['PF']['trades'] if t.get('xd')]
FIB=[0.236,0.382,0.5,0.618,0.786];RND=[0.30,0.45,0.55,0.70]
def stp(t):return t.get('stp') or t['e']*(1-t['dir']*0.05)
def path(t):return [d for d in days if t['d']<d<=t['xd']]
def add_r(t,F):
  s=t['dir'];e=t['e'];S=stp(t)
  if not (min(e,S)<F<max(e,S)):return None          # уровень должен быть между входом и стопом
  fill=None
  for d in path(t):
    H,L,C=OH[d]
    if (s>0 and L<=F) or (s<0 and H>=F):fill=d;break
  if not fill:return 0.0                              # не дошла — ордер не исполнился, долив = 0
  stopped=t.get('how') in('стоп','безубыток','стоп на цене 1-го входа')
  X=S if stopped else t['x']
  k=(1/3)/abs(F-S)                                    # qa·|F−S| = R/3  → долив весит 0,5% при базе 1,5%
  return k*(s*(X-F))-k*F*0.0011                       # в R, с комиссией 0,055%×2
def grid_A(t,r):
  i=days.index(t['d']) if t['d'] in OH else None
  if i is None or i<20:return None
  w=[OH[d] for d in days[i-20:i+1]];hi=max(x[0] for x in w);lo=min(x[1] for x in w)
  return hi-(hi-lo)*r if t['dir']>0 else lo+(hi-lo)*r
def grid_B(t,r):return t['e']+(stp(t)-t['e'])*r
out={}
for gname,g in (('A волна 20 дн.',grid_A),('B вход→стоп',grid_B)):
  for r in FIB+RND:
    v=[add_r(t,g(t,r)) for t in T if g(t,r) is not None];v=[x for x in v if x is not None]
    n=len(v);f=sum(1 for x in v if x!=0);tot=sum(v);won=sum(1 for x in v if x>0)
    out[f'{gname} {r:.3f}']={'n':n,'fills':f,'sum_R':round(tot,2),'avg_R_per_fill':round(tot/f,3) if f else None,'win_fill':round(won/f,3) if f else None,'fib':r in FIB}
    print(f"{gname:15s} {r*100:5.1f}% {'Фиб' if r in FIB else 'случ'} | сделок с уровнем {n:3d} | долив исполнен {f:3d} | итог {tot:+6.2f} R | на долив {tot/f if f else 0:+.3f} R | долив в плюс {won/f*100 if f else 0:4.0f}%")
base=sum(t['pnl'] for t in T);print('сделок',len(T),'| итог робота без доливов $',round(base,2))
json.dump({'note':'Где доливать по Фибоначчи: бэктест на 96 сделках робота (27.12.2026). Проверка, не внедрение.','rows':out},
  open(os.path.join(R,'data','research','katana_fib_add.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
