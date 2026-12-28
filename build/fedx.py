"""28.12.2026 (266): «крест 50/100 недель» баланса ФРС для вкладки «Макро» (Shinobi_Di: «да, давай на макро свой индикатор»).
Повод — пост в Телеграме: «золотой крест на балансе ФРС впервые с 2020, тогда BTC +919%». Цифры подтвердились по FRED WALCL
(крест вверх в неделю 18.11.2026, прошлый — 15.04.2020), но пост молчал о главном: +919% посчитаны до самой вершины, потом −77%;
масштаб 2020 (печатный станок) несравним с нынешним; сигнал запаздывает. Индикатор показывает и то, и другое.
Ряд WALCL (все активы ФРС, недельно, трлн $) с 2016 года — 100 недель на разгон средних к 2018; кресты 50/100 с ценой BTC (Bitstamp):
для креста вверх — пик за 24 месяца после креста и минимум за 400 дней после пика (только если окно уже закрыто).
Вызывается из robot_sync.py; отдельно: python3 fedx.py [/путь/к/btc-data] — дописывает DATA.macro2.fedx в data.json."""
import csv, json, sys, datetime as dt


def build(R):
    with open(f'{R}/data/fred_WALCL.csv') as f:
        wl = [(d, round(float(v) / 1e6, 4)) for d, v in list(csv.reader(f))[1:] if v not in ('', '.')]
    with open(f'{R}/data/btc_daily.csv') as f:
        BC = {r['date']: float(r['close']) for r in csv.DictReader(f)}
    BD = sorted(BC); WV = [v for _, v in wl]
    sma = lambda i, n: sum(WV[i - n + 1:i + 1]) / n
    def at(d):
        ks = [x for x in BD if x <= d]
        return BC[ks[-1]] if ks else None
    xs = []
    for i in range(100, len(WV)):
        a0, b0, a1, b1 = sma(i - 1, 50), sma(i - 1, 100), sma(i, 50), sma(i, 100)
        if (a0 - b0) * (a1 - b1) >= 0: continue
        d = wl[i][0]; up = a1 > b1; x = {'d': d, 'dir': 1 if up else -1, 'y1': round(WV[i] - WV[i - 52], 2)}
        bc = at(d)
        if bc:
            x['btc'] = round(bc)
            if up:
                end = (dt.date.fromisoformat(d) + dt.timedelta(days=730)).isoformat()
                win = [k for k in BD if d <= k <= end]
                if win and win[-1] < BD[-1]:
                    pk = max(win, key=lambda k: BC[k]); e2 = (dt.date.fromisoformat(pk) + dt.timedelta(days=400)).isoformat()
                    lo = min((k for k in BD if pk <= k <= e2), key=lambda k: BC[k])
                    x.update(pk=[pk, round(BC[pk])], lo=[lo, round(BC[lo])])
        xs.append(x)
    return {'w': [[d, v] for d, v in wl if d >= '2016-01-01'], 'x': xs,
            'src': 'FRED WALCL — все активы ФРС, недельно, трлн $; цена BTC — Bitstamp, закрытие дня'}


if __name__ == '__main__':
    R = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/btc-data'
    D = json.load(open('data.json', encoding='utf-8'))
    D['macro2']['fedx'] = F = build(R)
    json.dump(D, open('data.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('ФРС:', F['w'][-1], 'кресты:', [(x['d'], x['dir'], x.get('btc'), x.get('pk'), x.get('lo')) for x in F['x']])
