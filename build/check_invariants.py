# ПРОВЕРКА ИНВАРИАНТОВ (14.12.2026, после отката названия вкладки параллельной правкой со старой копии).
# Запускается в autobuild.sh: если ключевое решение пропало из кода — сборка падает и страница не публикуется.
# Добавил решение в закон — добавь его сюда.
import json,re,sys
H=open('btc_cycle_map.html',encoding='utf-8').read();P=open('paper.py',encoding='utf-8').read();E=open('pf_engine.py',encoding='utf-8').read()
D=json.load(open('data.json',encoding='utf-8'))
bad=[];CNT=[0]
def need(ok,what):
  CNT[0]+=1
  if not ok:bad.append(what)
need('data-t="kai">🤖 Живой счёт Kairos' in H and 'data-t="kai">🤖 Счёт Kairos' not in H,'кнопка вкладки называется «🤖 Живой счёт Kairos»')
need('Игор' not in H and 'Игор' not in json.dumps(D,ensure_ascii=False),'настоящее имя нигде не пишется (только Shinobi_Di)')
need(re.search(r"nom=bal\*R\.get\('risk',RISK\)/st",P) is not None,'paper.py: номинал от риска (баланс × 1,5% ÷ стоп)')
need('RISK=0.015' in P and 'RISK=0.015' in E,'риск на сделку 1,5%')
need('PF_SLIP=' in P and 'slip=PF_SLIP' in P,'проскальзывание стопа передаётся в движок портфеля')
need(re.search(r"ddw=max\(ddw,1-eqw\[d\]/pk\);pk=max\(pk,eqc\[d\]\)",E) is not None,'просадка: сначала сравнение с прошлым пиком, потом обновление пика')
need("r['eq']=[[d,round(v,2)]" in P and 'A.eq&&A.eq.length' in H,'сайт рисует кривую движка портфеля')
need('honestRows' in H and 'zAt(Rh,i)' in H,'прогноз без подглядывания (honestRows/zAt)')
need('simSizeRisk' in H,'симулятор ставит объём под риск 1,5%')
need('DATA.sig_pf' in H,'сигналы T3★/O★ на странице')
need("kw.setdefault('slip',SLIP)" in open('../tools/research/pf_audit.py',encoding='utf-8').read(),'аудит портфеля считает с тем же проскальзыванием, что фаворит')
need('PK=max(PK,B)   # 14.12' in E,'пик стоп-крана — после всех выходов дня')
# 27.12 (217): метки конфликта слияния не уходят на сайт (13.12 и 27.12 уходили: rebase/stash pop с конфликтом, git add добавил файл с метками)
import os as _os
_mk=[f for f in ('btc_cycle_map.html','data.json','../index.html') if _os.path.exists(f) and re.search(r'^(<<<<<<< |>>>>>>> |=======$)',open(f,encoding='utf-8').read(),re.M)]
need(not _mk,'нет меток конфликта слияния (<<<<<<< / ======= / >>>>>>>) в '+', '.join(_mk))
pf=(D.get('replay') or {}).get('PF') or {}
need(bool(pf.get('eq')) and abs(pf['eq'][-1][1]-pf.get('bal',0))<1,'кривая фаворита заканчивается на его балансе')
_i=P.index('_pf=merge_pf');need('risk=0.03' not in P[_i:_i+200] and 'PF_RISK=RISK' in P and abs(((D.get("replay") or {}).get("PF") or {}).get("bal",0)-((D.get("replay") or {}).get("PF3") or {}).get("bal",0))>1,'живой счёт фаворита — риск 1,5%; ступень 3% только в реплее')
need(isinstance(D.get('updated'),str) and 'сборка робота' in D['updated'],'дата обновления ставится роботом')
# 15.12 (аудит-PDF P0): версия правил у живого счёта и журнал проверки на новых данных (фаворит vs C+E)
_rv=re.search(r"RULES_V='([^']+)'",P)
need(_rv is not None and (D.get('paper_pf') or {}).get('rv')==_rv.group(1) and all(t.get('rv')==_rv.group(1) for t in (D.get('paper_pf') or {}).get('open_all',[])),'версия правил у живого счёта и его сделок')
need(isinstance(D.get('fwd'),dict) and 'PF' in D['fwd'] and 'CE' in D['fwd'] and 'kaiFwd()' in H,'проверка на новых данных: фаворит и C+E параллельно')
# 16.12 (16): Реплей = только системы на едином движке, архив не возвращается
_rp=D.get('replay') or {}
need(all(k in _rp and _rp[k].get('eq') for k in ('PF','CEc','Cc','Ec','T3c','Oc')) and not any(k in _rp for k in ('A','B','D','F','K','S','S2','T','T2'))
     and "RPENG={PF:'PF',CE:'CEc',C:'Cc',E:'Ec',T3:'T3c',O:'Oc'}" in H and 'accountsBlock' not in H,'Реплей: все кнопки на движке фаворита, архива нет')
# 16.12 (20): сигнал ≠ вход — у сделок живого счёта есть день сигнала, на странице есть метки сделок и серые «пропуски»
need(all(t.get('sd') for t in (D.get('paper_pf') or {}).get('trades',[])) and 'robotTradesLine()' in H and 'evSkip(' in H and 'calWarn()' in H,'сигнал ≠ вход: sd у сделок, метки входа/выхода, пропуски по событиям')
# 16.12 (25): тесты математики в сборке, интервалы реплея, хронология аудитов
need(all(((D.get('replay') or {}).get(k) or {}).get('ci') for k in ('PF','CEc','Cc','Ec','T3c','Oc')) and 'rpCiTxt(' in H and 'AUDIT_LOG.md' in H and 'test_math.py' in open('autobuild.sh',encoding='utf-8').read(),'интервалы реплея, хронология аудитов, тесты математики в сборке')
# 17.12 (34): совокупность факторов — робот считает, страница и бот показывают; наблюдение, не фильтр
need((D.get('conf') or {}).get('now') is not None and '${confBlock()}' in H and 'Совокупность' in open('../tools/tg_shot.py',encoding='utf-8').read(),'совокупность факторов: D.conf, блок 🧩 в журнале Kairos, строка в боте')
# 19.12 (42): таблица гипотез и разборов в работе
need(isinstance((D.get('hyp') or {}).get('items'),list) and '${hypBlock()}' in H,'гипотезы и разборы: D.hyp и блок 🧪 во вкладке Kairos')
# 20.12 (57): замок З6 — при изолированной марже ×5 (формула Bybit) ликвидация каждой сделки реплея и живого счёта дальше её стопа
def _liq(d,e,L=5,mmr=0.005):return e*(1-1/L)/(1-mmr) if d>0 else e*(1+1/L)/(1+mmr)
_trs=(((D.get('replay') or {}).get('PF') or {}).get('trades') or [])+((D.get('paper_pf') or {}).get('trades') or [])
need(len(_trs)>0 and all((t['stp']>_liq(t['dir'],t['e'])) if t['dir']>0 else (t['stp']<_liq(t['dir'],t['e'])) for t in _trs if t.get('stp') and t.get('e')) and 'Hedge Mode' in open('../docs/README_KAIROS.md',encoding='utf-8').read(),'З6: при ×5 изолированной ликвидация дальше стопа у всех сделок; настройка счёта описана')
# 16.12 (22): календарь событий не должен кончаться (иначе правило событий молча выключается) — предупреждение, сборку не останавливает
import datetime as _dt3
_lim=(_dt3.date.today()+_dt3.timedelta(days=21)).isoformat();_ev=sorted(e['d'] for e in D.get('cal',[]) if (e.get('imp') or 0)>=3)
if not _ev or _ev[-1]<_lim:print('⚠ ПРЕДУПРЕЖДЕНИЕ: календарь ФРС/CPI/NFP заканчивается',_ev[-1] if _ev else '—','— внести новые даты (federalreserve.gov, bls.gov)')
# 22.12 (93): Зеркало дисциплины в карте — движок симулятора, двойник по правилам, индекс 2.0 (эталон tools/research/mirror2.py)
need('data-t="sim">🪞 Зеркало' in H and 'function renderMirror()' in H,'вкладка «🪞 Зеркало»: симулятор + двойник + паспорт')
need('SLIP=0.002' in H and "if(why==='стоп')px=px*(1-p.side*SLIP)" in H,'стоп симулятора исполняется с проскальзыванием 0,2%, как у робота')
need('Br*0.015/dist' in H and 'p.pnl=p.side*(p.x-p.e)*p.q-p.N*FEE*2+mirFundTo(p,p.xd)' in H,'двойник: риск 1,5% баланса, комиссия 0,055%×2 и фандинг')
need('Math.max(mirPlanRate(b0,d0,plan),mirRStar())' in H and 'ex=Math.min(1,n/10)' in H,'индекс 2.0: цель не ниже темпа ★, риск и кривая — с опытом 10 сделок')
# 22.12 (94): Зеркало — два окна друг против друга; книга — главы подряд
need('class=mirw' in H and 'class=mirg' in H,'Зеркало: два окна друг против друга со стеклом посередине')
need('if(bkAuto()&&bkGoNext(sc))return;' in H and 'if(bkAuto()&&bkGoNext(BKT.sc))return;' in H,'книга: по концу главы звучит следующая (mp3 и голос телефона)')
# 22.12 (95): стоп и тейк жёстко — только из рекомендованных, без них нет входа, после входа не переносятся; слева в Зеркале — ★ Kairos
need("function simEdit(id,k,v){if(k==='st'||k==='tk')return;" in H and 'Стоп $<input' not in H and "onchange=\"simEdit(" not in H and "if(!c.st||!c.tk){alert(" in H and "if(c.liqFirst){alert(" in H,'стоп и тейк: только рекомендованные, обязательны, не переносятся; ликвидация дальше стопа')
need('⚔️ ★ KAIROS' in H,'Зеркало: слева счёт ★ Kairos, справа ты')
need("bkAudPlay(nx,ui,V,false);opn();" in H and "if(!bkSndOn()||BKQUIET)return;" in H,'книга на айфоне: следующая глава стартует сразу, свиток открывается молча (второй звук ставит голос на паузу)')
need("eK=PP.bal!=null?PP.bal:" in H and 'тот же, что во вкладке' in H,'Зеркало: слева настоящий живой счёт ★ — тот же, что во вкладке Kairos')
_VT=open('voice_text.py',encoding='utf-8').read()
need("('Shinobi_Di', 'Шиноби')" in _VT and "elif _gen_before(s, i): kw = dict(case='genitive')" in _VT and "replace(/Shinobi_Di/g,'Шиноби')" in H,'голос: «Шиноби»; числа после предлогов — в родительном, даты — порядковыми')
need('const RISK_MAX=2;' in H and 'c.riskPct>RISK_MAX){alert(' in H,'риск на сделку больше 2% — симулятор не открывает (жёстко)')
need('function simMaxM()' in H and 'max=${MX}' in H and 'const MX=simClampM();' in H,'объём только в рамках стопа: ползунок маржи кончается на потере 2% до стопа')
need('const lineHit=e=>{return null;' in H and "'⇕ '+nm+'стоп" not in H and 'тяни линии ⇕ на графике' not in H,'стоп и тейк открытой позиции нельзя тянуть на графике (замок)')
need("if(w<0)why.push('ветер встречный')" not in H and "v='Пропуск'" in H,'Вывод сейчас: ветер компаса — фон, вход отменяет только замок (день события)')
need('id=lvlMap' in H and 'const LVB=' in H and 'lvPaint(t)' in H,'схема «что главное» в Руководстве и метки уровня на вкладках')
_TV=open('../tools/tg_voice.py',encoding='utf-8').read();_TY=open('../.github/workflows/tg.yml',encoding='utf-8').read()
need("os.environ.get('VOICE_PREP','')=='1' and SLOT and not ALERT and not EVONLY" in open('../tools/tg_shot.py',encoding='utf-8').read() and 'sendVoice' in _TV and 'if voice:' in _TV and 'python tools/tg_voice.py say' in _TY and "if: always() && needs.shot.outputs.voice == 'yes'" in _TY,'голосовое Kairos к плановым выпускам: срочные без голоса, голос не вышел — выпуск уходит без него')
_B=open('../book/kodeks.md',encoding='utf-8').read();_m=re.search(r'<span id=ninv>(\d+)</span>',H);_k=re.search(r'(\d+) ключев',_B)
need(_m and _k and int(_m.group(1))==CNT[0]+1==int(_k.group(1)),'число инвариантов в Руководстве и книге совпадает с проверкой ('+str(CNT[0]+1)+')')
if bad:
  print('ИНВАРИАНТЫ НАРУШЕНЫ:');[print(' ✘',b) for b in bad];sys.exit(1)
print('инварианты: все',CNT[0],'на месте')
