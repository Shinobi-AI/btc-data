# 27.12.2026 (249): ПЕРЕСЧЁТ РОБОТА ПОД ПРАВИЛО SHINOBI_DI «не больше 2 позиций, вторая только встречная» (режим Hedge Bybit).
# Бэктест — проверка, а не внедрение (З1: правила робота не меняются без решения). Движок тот же — build/pf_engine.py;
# здесь в его копии меняется только условие входа. Данные — build/data.json (те же сделки систем C, E, T3, O, что у реплея).
#  V0 — как сейчас: до 3 позиций от разных систем, каждая 1,5% на стоп;
#  V1 — «пропуск»: позиций ≤ 2 и только встречные; сигнал в ту же сторону при открытой позиции — пропуск;
#  V2 — «долив» (Катана, как Hedge Bybit с частичными стопами): в ту же сторону можно, но это долив в ту же позицию,
#       и риск всей стороны (все доливы до своих стопов) ≤ 2% → второй ногой только 0,5%, третьей — нельзя.
import json,os,sys,re,types
R=os.path.join(os.path.dirname(__file__),'..','..');sys.path.insert(0,os.path.join(R,'build'))
D=json.load(open(os.path.join(R,'build','data.json'),encoding='utf-8'))
src=open(os.path.join(R,'build','pf_engine.py'),encoding='utf-8').read()
a="      if len(opn)>=maxpos:skip.append({'d':t['d'],'src':t['src'],'dir':t['dir']});continue"
b="      if GATE(t,opn,maxpos):skip.append({'d':t['d'],'src':t['src'],'dir':t['dir']});continue"
c="      r0=trade_risk(t)*risk/RISK;r=min(r0,cap)"
d_="      r0=trade_risk(t)*risk/RISK;r=min(r0,cap);r=RCAP(t,opn,r)\n      if r<=1e-9:skip.append({'d':t['d'],'src':t['src'],'dir':t['dir']});continue"
assert src.count(a)==1 and src.count(c)==1
OH={}
for r in (D.get('hist') or [])+(D.get('dayx') or [])+D['day']:OH[r[0]]=(r[1],r[2],r[3])
FD={k:v for k,v in D.get('funding',[])}
S=[(k,D['replay'][k]['trades']) for k in ('C','E','T3','O')]
def engine(gate,rcap):
  m=types.ModuleType('pfv');m.__dict__['GATE']=gate;m.__dict__['RCAP']=rcap
  exec(compile(src.replace(a,b).replace(c,d_),'pfv','exec'),m.__dict__);return m
same=lambda t,opn:[o for o in opn if o['dir']==t['dir']]
V={'V0 как сейчас (до 3)':(lambda t,o,mp:len(o)>=mp,lambda t,o,r:r),
   'V1 пропуск (≤2, только встречные)':(lambda t,o,mp:len(o)>=2 or bool(same(t,o)),lambda t,o,r:r),
   'V2 долив, риск стороны ≤2%':(lambda t,o,mp:False,lambda t,o,r:max(0.0,min(r,0.02-sum(x['risk'] for x in same(t,o)))))}
V['V1б пропуск при риске 2% (предел Зеркала)']=V['V1 пропуск (≤2, только встречные)']
RK={'V1б пропуск при риске 2% (предел Зеркала)':0.02}
out={}
for nm,(g,rc) in V.items():
  rk=RK.get(nm,0.015);e=engine(g,rc);res=e.run(S,OH,FD,'2024-01-11',maxpos=3,b0=1000.,risk=rk,cap=rk,brake=0.11,slip=0.002)
  st=res['stats'];T=res['trades'];w=sum(1 for t in T if t['pnl']>0)
  out[nm]={'bal':res['bal'],'ret':st.get('ret'),'cagr':st.get('cagr'),'dd_day':st.get('dd_day'),'dd_close':st.get('dd_close'),'w30':st.get('w30'),
           'n':len(T),'win':round(w/len(T),3) if T else None,'skip':len(res['skipped']),'y':st.get('y')}
  print(f"{nm:36s} баланс ${res['bal']:8.2f} | доход {st['ret']*100:6.1f}% | CAGR {st['cagr']*100:5.1f}% | просадка дня {st['dd_day']*100:4.1f}% | худшие 30 дн {st['w30']*100:5.1f}% | сделок {len(T)} (в плюс {w/len(T)*100:.0f}%) | пропусков {len(res['skipped'])}")
  print('   по годам:',{k:f"{v*100:.1f}%" for k,v in (st.get('y') or {}).items()})
base=D['replay']['PF']['bal'];print('сверка V0 с реплеем на сайте:',base)
os.makedirs(os.path.join(R,'data','research'),exist_ok=True)
json.dump({'note':'Пересчёт портфеля робота под правило «≤2 позиций, только встречные» (27.12.2026). Проверка, не внедрение.','from':'2024-01-11','variants':out,'replay_bal':base},
  open(os.path.join(R,'data','research','robot_hedge_rule.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
