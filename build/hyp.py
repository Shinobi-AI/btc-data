# 19.12.2026 (Shinobi_Di): «табличка с гипотезами сверху, журнал Kairos ниже пополняется уже не актуальными».
# Читает data/hypotheses.json (правит Kairos), проверяет уровни разборов по ЗАКРЫТИЯМ 4Ч (спот Binance) после времени разбора,
# сработавшие — переносит в дневник Kairos (один раз) и убирает из таблицы «в работе». Наблюдение: на сигналы не влияет.
import json,csv,os,datetime as dt
D=json.load(open('data.json'))
H=json.load(open('../data/hypotheses.json'))
R=[r for r in csv.reader(open('../data/binance_btc_4h.csv')) if r and r[0][:2]=='20']
LOG=D.setdefault('kairos_log',[])
have={e.get('key') for e in LOG if isinstance(e,dict)}
act=[];done=0
for it in H['items']:
    it=dict(it)
    if it.get('levels'):
        hit=None
        for r in R:
            if r[0]<=it.get('from',''):continue
            c=float(r[4])
            for L in it['levels']:
                if (L['dir']>0 and c>L['price']) or (L['dir']<0 and c<L['price']):
                    hit={'lab':L['lab'],'dir':L['dir'],'price':L['price'],'bar':r[0],'close':c};break
            if hit:break
        if hit:
            k='hyp:'+it['id']
            if k not in have:
                t=(dt.datetime.strptime(hit['bar'],'%Y-%m-%dT%H')+dt.timedelta(hours=5)).strftime('%Y-%m-%d %H:%M')   # закрытие свечи (+4 ч) по Гааге (+1 ч)
                arrow='▲' if hit['dir']>0 else '▼'
                LOG.append({'t':t,'key':k,'what':f"Разбор {it['d'][:10][8:10]}.{it['d'][5:7]} закрыт: {arrow} {hit['lab']}",
                            'why':f"«{it['title']}». Свеча 4Ч {hit['bar'][8:10]}.{hit['bar'][5:7]} {hit['bar'][11:13]}:00 UTC закрылась на ${hit['close']:,.0f} — за уровнем ${hit['price']:,.0f}. Проверено роботом по свечам; разбор перенесён из таблицы «в работе».".replace(',',' '),
                            'rv':LOG[-1].get('rv') if LOG else None})
                done+=1
            continue
        last=float(R[-1][4]) if R else None
        it['now']={'bar':R[-1][0] if R else None,'close':last}
    if it.get('progress')=='prints':
        I=(D.get('prints') or {}).get('items',[]);it['stat']=f"случаев {len(I)}, закрыто {sum(1 for z in I if z.get('r') is not None)}"
    if it.get('progress')=='conf':
        J=(D.get('conf') or {}).get('journal',[]);it['stat']=f"★-сделок с метками {len(J)}"
    if it.get('progress')=='O':
        T=[t for t in (D.get('paper_pf') or {}).get('trades',[]) if t.get('src')=='O'];N=len((D.get('paper_pf') or {}).get('trades',[]))
        it['stat']=f"живых сделок фаворита {N}, из них O {len(T)}, итог O ${sum(t.get('pnl',0) for t in T):+.2f}"
    if it.get('progress')=='macz':
        # 28.12.2026 (274): живые случаи «быстрая линия экономики через 0» после даты записи (правила те же, что на графике Макро:
        # подтверждение 7 дн., повтор в ту же сторону ближе 56 дн. не считается, итог — цена BTC через 120 дн.)
        Hh=(D.get('compass') or {}).get('hist') or [];Dh=[r[0] for r in Hh];import bisect
        def at(x):
            i=bisect.bisect_left(Dh,x);return Hh[i] if i<len(Hh) else None
        pl=lambda x,n:(dt.date.fromisoformat(x)+dt.timedelta(days=n)).isoformat();S=[];last={1:'2000-01-01',-1:'2000-01-01'}
        for i in range(1,len(Hh)):
            a_,b_=Hh[i-1][6],Hh[i][6]
            if a_ is None or b_ is None:continue
            for dr in (1,-1):
                if not(a_*dr<=0<b_*dr):continue
                c=at(pl(Hh[i][0],7))
                if not c or c[6] is None or c[6]*dr<=0:continue
                if (dt.date.fromisoformat(c[0])-dt.date.fromisoformat(last[dr])).days<56:continue
                last[dr]=c[0]
                if c[0]>=it['d']:
                    e=at(pl(c[0],120));ok=e and e[0]<=pl(c[0],127) and c[4] and e[4]
                    S.append((dr,None if not ok else (e[4]>c[4])==(dr>0)))
        f=Hh[-1][6] if Hh else None;cl=[x for x in S if x[1] is not None]
        it['stat']=(f"живых случаев {len(S)} (▲ {sum(x[0]>0 for x in S)}, ▼ {sum(x[0]<0 for x in S)}), закрыто через 4 мес. {len(cl)}, сбылось {sum(x[1] for x in cl)}" if S else
                    "живых случаев пока нет — ждём пересечения нуля (быстрая сейчас "+(f"{f:+.2f}".replace('-','−').replace('.',','))+")")
    act.append(it)
D['hyp']={'items':act,'note':H.get('note')}
json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print('гипотезы: в работе',len(act),'| закрыто сейчас',done)
