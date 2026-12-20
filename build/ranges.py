"""20.12 (46): БЛОКИ (боковые диапазоны) — наблюдение, не сигнал (З1/З5).
Блок = отрезок, где ЗАКРЫТИЯ свечей ходят в коридоре не шире k×ATR(14) не меньше minN свечей.
Тени — проколы, границу не двигают (рисуем их отдельно бледно). Блок закрыт, когда свеча закрылась за коридором: выход вверх/вниз.
Верх и низ блока продлеваем тонкой линией к цене — уровни «перемычки»; после выхода вниз верх/низ работают как сопротивление (и наоборот).
Без заглядывания: блок известен только после закрытия свечи выхода. Пишет D.rng и строку D.conf.now.rng."""
import csv,json,datetime as dt,sys
def ms(s):
    f='%Y-%m-%dT%H' if 'T' in s else '%Y-%m-%d'
    return int(dt.datetime.strptime(s,f).replace(tzinfo=dt.timezone.utc).timestamp()*1000)
def load(path,tcol):
    R=[r for r in csv.DictReader(open(path)) if r.get(tcol)]
    now=dt.datetime.now(dt.timezone.utc).timestamp()*1000
    while R and ms(R[-1][tcol])+(14400000 if 'T' in R[-1][tcol] else 86400000)>now:R.pop()   # незакрытую свечу не берём
    return [r[tcol] for r in R],[float(r['open']) for r in R],[float(r['high']) for r in R],[float(r['low']) for r in R],[float(r['close']) for r in R]
def boxes(T,O,H,L,C,K=3.0,minN=12):
    N=len(C);tr=[H[0]-L[0]]+[max(H[i]-L[i],abs(H[i]-C[i-1]),abs(L[i]-C[i-1])) for i in range(1,N)]
    atr=[sorted(tr[max(0,i-49):i+1])[len(tr[max(0,i-49):i+1])//2] for i in range(N)]   # медиана TR за 50 свечей: обвал не раздувает коридор
    out=[];s=0
    while s<N-1:
        hi=lo=C[s];j=s+1;brk=None
        while j<N:
            nh=max(hi,C[j]);nl=min(lo,C[j])
            if lo<=C[j]<=hi or nh-nl<=K*atr[j-1]:
                hi,lo=nh,nl;j+=1;continue
            brk=j;break
        n=(brk if brk is not None else N)-s
        if n>=minN:
            d=None if brk is None else (1 if C[brk]>hi else -1)
            out.append({'s':ms(T[s]),'e':ms(T[(brk if brk is not None else N)-1]),'hi':round(hi,1),'lo':round(lo,1),'wh':round(max(H[s:(brk or N)]),1),'wl':round(min(L[s:(brk or N)]),1),'n':n,
                        'brk':d,'bt':T[brk] if brk is not None else None,'i':s,'j':brk})
            s=brk if brk is not None else N
        else:
            s+=1
    return out
if __name__=='__main__':
    D=json.load(open('data.json'))
    cfg={'4h':('../data/binance_btc_4h.csv','time_utc',12),'1d':('../data/btc_daily.csv','date',10)}
    R={'rule':'блоки v1: тела свечей в коридоре ≤3×ATR(14), 4Ч от 12 свечей, 1Д от 10 — наблюдение, не сигнал'}
    for tf,(p,tc,mn) in cfg.items():
        T,O,H,L,C=load(p,tc);B=boxes(T,O,H,L,C,3.0,mn)
        keep=B[-3:]
        for b in keep:b.pop('i');b.pop('j')
        R[tf]={'boxes':keep,'close':C[-1],'last':T[-1]}
    def txt(tf,nm):
        z=R[tf]['boxes'];c=R[tf]['close']
        if not z:return []
        b=z[-1];k=lambda v:f"${v/1000:.1f}K"
        if b['brk'] is None:return [f"в блоке {nm} {k(b['lo'])}–{k(b['hi'])}"]
        pos='выше' if c>b['hi'] else 'ниже' if c<b['lo'] else 'внутри'
        return [f"{'▲' if b['brk']>0 else '▼'} выход из блока {nm} {b['bt'][8:10]}.{b['bt'][5:7]}, цена {pos} ({k(b['lo'])}–{k(b['hi'])})"]
    D.setdefault('conf',{}).setdefault('now',{})['rng']=' · '.join(txt('4h','4Ч')+txt('1d','1Д')) or 'блоков нет'
    D['rng']=R;json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
    print('блоки:',D['conf']['now']['rng'])
