"""27.12.2026 (Shinobi_Di: «объединить дорогие/дешёвые деньги с нашим ETF-индикатором»). Бэктест-проверка, НЕ правило (З1, З5).
Сделки реплея по сигналам ETF (C★ LONG «ETF↑», E★ SHORT «капитуляция ETF↓») и весь C+E — без фильтра и с фильтром по циклу
макро-компаса на дату СИГНАЛА (фаза ST известна в тот день, поворот засчитан после 7 дней — без заглядывания вперёд):
лонг только когда деньги дешевеют (ST=+1), шорт — когда дорожают (ST=−1); ST=0 (до первого поворота) — пропускаем фильтр.
Заранее: фильтр принимаем, только если он лучше и в первой, и во второй половине сделок. Запуск: python3 macro_etf_filter.py <папка build>"""
import json,runpy,sys,os
B=sys.argv[1] if len(sys.argv)>1 else '/tmp/mcb/build'
cwd=os.getcwd();os.chdir(B);NS=runpy.run_path('macro_compass.py');os.chdir(cwd)
CAL,ST=NS['CAL'],NS['ST'];ph={d.isoformat():s for d,s in zip(CAL,ST)}
def phase(d):
    while d not in ph and d>'2013':
        import datetime as dt;d=(dt.date.fromisoformat(d)-dt.timedelta(days=1)).isoformat()
    return ph.get(d,0)
R=json.load(open(os.path.join(B,'data.json')))['replay']
def stats(T):
    if not T:return 'n=0'
    s=0;pk=0;dd=0
    for t in sorted(T,key=lambda t:t['xd']):s+=t['pnl'];pk=max(pk,s);dd=max(dd,pk-s)
    w=sum(t['pnl']>0 for t in T)
    return f"n={len(T):2d} побед {w*100/len(T):3.0f}% итог {s:+7.1f}$ ср.{s/len(T):+6.1f}$ просадка {dd:5.1f}$"
def run(name,T):
    for t in T:t['ph']=phase(t['sd'])
    ok=[t for t in T if t['ph'] in (0,t['dir'])];bad=[t for t in T if t['ph'] not in (0,t['dir'])]
    T=sorted(T,key=lambda t:t['sd']);mid=T[len(T)//2]['sd']
    print(f"\n== {name}\n  без фильтра:      {stats(T)}\n  с фильтром:       {stats(ok)}\n  отсеяно фильтром: {stats(bad)}")
    for lab,sel in ((f'1-я половина (до {mid})',lambda t:t['sd']<mid),(f'2-я половина (с {mid})',lambda t:t['sd']>=mid)):
        a=[t for t in T if sel(t)];b=[t for t in ok if sel(t)]
        print(f"  {lab}: без {stats(a)}\n  {' '*len(lab)}  с   {stats(b)}")
    return ok,bad
C=[dict(t) for t in R['C']['trades']];E=[dict(t) for t in R['E']['trades']]
run('Только ETF-сигналы: C★ LONG «ETF↑» + E★ SHORT «капитуляция ETF↓»',[t for t in C+E if t['why'].startswith('ETF↑') or t['why'].startswith('капитуляция')])
run('C★ LONG «ETF↑»',[t for t in C if t['why'].startswith('ETF↑')])
run('E★ SHORT «капитуляция ETF↓»',[t for t in E if t['why'].startswith('капитуляция')])
run('Весь C+E (с «выдохом» и фандингом)',C+E)
