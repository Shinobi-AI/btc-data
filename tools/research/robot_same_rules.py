# 27.12.2026 (255): РОБОТ ПО ПРАВИЛАМ ЧЕЛОВЕКА (Shinobi_Di: «нужно, чтобы у нас с роботом были одинаковые правила»; «проверить Катану
# с уровнями Фибоначчи на роботе тестами — доходность, убытки»). Бэктест — проверка, а не внедрение. Движок тот же (build/pf_engine.py),
# меняется только условие входа, плюс вторая часть входа как отдельная «нога» той же позиции:
#  • позиций ≤ 2, вторая только встречная; сигнал в ту же сторону при открытой позиции — пропуск;
#  • у открытой позиции — лимит второй части на уровне Фибоначчи пути «вход → стоп» (38,2 / 50 / 61,8%); исполняется, если дневная
#    свеча до выхода позиции задела уровень; риск второй части = 2% − 1,5% = 0,5% счёта; выход — вместе с позицией (её стоп или срок);
#  • свеча, где задеты и уровень, и стоп, — сначала исполнение, потом стоп (худший случай). Нога входит по цене уровня на закрытии дня
#    исполнения (движок открывает позиции на закрытии), комиссия, фандинг, проскальзывание стопа 0,2% — как у всех сделок.
import json,os,sys,types
R=os.path.join(os.path.dirname(__file__),'..','..');sys.path.insert(0,os.path.join(R,'build'))
D=json.load(open(os.path.join(R,'build','data.json'),encoding='utf-8'))
src=open(os.path.join(R,'build','pf_engine.py'),encoding='utf-8').read()
a="      if len(opn)>=maxpos:skip.append({'d':t['d'],'src':t['src'],'dir':t['dir']});continue"
b="      if GATE(t,opn,maxpos):skip.append({'d':t['d'],'src':t['src'],'dir':t['dir']});continue"
assert src.count(a)==1
OH={}
for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
days=sorted(OH);FD={k:v for k,v in D.get('funding',[])}
S=[(k,D['replay'][k]['trades']) for k in ('C','E','T3','O')]
def engine(gate):
  m=types.ModuleType('pfv');m.__dict__['GATE']=gate;exec(compile(src.replace(a,b),'pfv','exec'),m.__dict__);return m
def run(gate,srcs,risk=0.015):
  return engine(gate).run(srcs,OH,FD,'2024-01-11',maxpos=3,b0=1000.,risk=risk,cap=risk,brake=0.11,slip=0.002)
base=lambda t,o,mp:len(o)>=mp
main=lambda t,o:[x for x in o if not x.get('leg')]
human=lambda t,o,mp:(False if t.get('leg') else (len(main(t,o))>=2 or any(x['dir']==t['dir'] for x in main(t,o))))
STOPH=('стоп','безубыток','стоп на цене 1-го входа')
def stp(t):return t.get('stp') or t['e']*(1-t['dir']*0.05)
def legs(opened,r):
  out=[]
  for t in opened:
    S_=stp(t);F=t['e']+(S_-t['e'])*r
    if not (min(t['e'],S_)<F<max(t['e'],S_)):continue
    for d in [x for x in days if t['d']<x<=t['xd']]:
      H,L,C=OH[d]
      if (t['dir']>0 and L<=F) or (t['dir']<0 and H>=F):
        lg={k:t[k] for k in ('dir','xd','how') if k in t};lg.update(d=d,e=round(F,2),x=t['x'],stp=S_,rk=0.005,leg=1,src='K',
            why=f"вторая часть {r*100:.1f}% (Катана) к {t['src']} {t['d']}")
        out.append(lg);break
  return out
def row(nm,res):
  st=res['stats'];T=res['trades'];L_=[t for t in T if t.get('leg')];M=[t for t in T if not t.get('leg')]
  w=sum(1 for t in M if t['pnl']>0);lp=sum(t['pnl'] for t in L_);lw=sum(1 for t in L_ if t['pnl']>0)
  return {'name':nm,'bal':res['bal'],'ret':st['ret'],'cagr':st['cagr'],'dd_day':st['dd_day'],'dd_close':st['dd_close'],'w30':st['w30'],
          'trades':len(M),'win':round(w/len(M),3),'legs':len(L_),'legs_pnl':round(lp,2),'legs_win':round(lw/len(L_),3) if L_ else None,'skip':len(res['skipped']),'y':st.get('y')}
out=[]
out.append(row('Робот как сейчас: до 3 позиций, без второй части',run(base,S)))
h=run(human,S);out.append(row('Правила человека без Катаны: ≤2, только встречные',h))
opened=[t for t in h['trades']]
for r in (0.382,0.5,0.618):
  lg=legs(opened,r);res=run(human,S+[('K',lg)]);out.append(row(f'Правила человека + Катана {r*100:.1f}%',res))
for o in out:
  print(f"{o['name']:52s} ${o['bal']:8.2f} | {o['ret']*100:+6.1f}% | в год {o['cagr']*100:4.1f}% | просадка дня {o['dd_day']*100:4.1f}% | худшие 30 дн {o['w30']*100:5.1f}% | сделок {o['trades']} (в плюс {o['win']*100:.0f}%) | вторых частей {o['legs']}" + (f" итог ${o['legs_pnl']:+.0f}, в плюс {o['legs_win']*100:.0f}%" if o['legs'] else ''))
  print('   по годам:',{k:f"{v*100:+.1f}%" for k,v in (o['y'] or {}).items()})
json.dump({'note':'Робот по правилам человека (≤2 встречные + вторая часть по Фибоначчи), 2024-01-11 → конец данных. Проверка, не внедрение.','rows':out},
  open(os.path.join(R,'data','research','robot_same_rules.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
