"""27.12.2026 — «СКРЫТЫЙ ПОКУПАТЕЛЬ» НА КОФЕ. Песочница: на сайт ничего, правила не трогает (З1, З6).
Shinobi_Di (разговор 27.12, недельный график KC1!): «красные столбики дельты всё мельче — продавец выдыхается, я за рост»;
«у нас по истории показывало, что в рост лучше работают эти столбики… если перенести закономерность»; на предложение
прогнать правило на истории кофе — «давай». Kairos до прогона: на BTC правило проверяли на 4Ч-дельте Binance, на кофе
никто не мерил; переносить цифры нельзя, только гипотезу.

ПРАВИЛА ЗАПИСАНЫ ДО ПРОГОНА (коммит с этим файлом — метка времени; данных по кофе ещё не видели):
• ДАННЫЕ: Yahoo KC=F (Coffee C, ближний фьючерс ICE, склейка без поправки на смену контракта), дневки OHLCV, range=max.
  Начало — с первого дня, после которого объём есть (>0) у 90% из следующих 250 дней.
• ДЕЛЬТА: настоящей дельты (покупки минус продажи по рынку) по кофе в бесплатных данных нет. Приближение — как у
  TradingView «Volume Delta» через младший таймфрейм, только грубее: день — объём со знаком свечи (C>O → +V, C<O → −V,
  C=O → 0); неделя — сумма дневных за неделю. У TradingView внутри недели берутся часовые/минутные свечи.
• ТАЙМФРЕЙМ: главный — неделя (как график Shinobi_Di), справочно — день.
• ПРАВИЛО A «скрытый покупатель» — hidden_buyer2.py (17.12) без правок: окно 24 бара; шум — медиана |d| за 24 бара до
  текущего; всплеск — локальный максимум зелёной дельты (не ниже 2 соседей слева и тех соседей справа, что уже были до
  текущего бара) и d > 2 × шум; три самых больших всплеска в окне, по времени каждый НИЖЕ предыдущего; ритм — промежутки
  ≥ 3 баров и короткий ÷ длинный ≥ 0,6; сигнал на баре j: после третьего всплеска ≤ 6 баров, d[j] выше наклонной через
  1-й и 3-й всплеск, выше третьего и > 2 × шум → LONG. Пауза после сигнала 12 баров.
• ПРАВИЛО B «скрытый продавец» — зеркало A на красной дельте (−d) → SHORT.
• ПРАВИЛО C «продавец выдыхается» — чтение Shinobi_Di 27.12: три красных всплеска (−d — локальный максимум, > 2 × шум),
  каждый по модулю МЕНЬШЕ предыдущего, ритм как в A; пробоя не ждём: сигнал LONG на первом баре j, где третий всплеск
  уже подтверждён двумя барами справа (s3 ≤ j−2) и прошло не больше 6 баров (s3 ≥ j−6). Пауза 12 баров.
• ИТОГ: доход по направлению сигнала от закрытия бара j через 4 / 8 / 13 недель (день: 20 / 40 / 60 дней).
  Победа — цена ушла в сторону сигнала. База — все бары (то же направление). p — доля из 5000 случайных выборок баров
  того же размера, у которых средний доход ≥ наблюдаемого. Половины — первая и вторая половина сигналов по времени.
• ГЛАВНЫЕ ЗАМЕРЫ (2 шт.): неделя, 8 недель, правило A и правило C. Порог каждого p < 0,025 (две проверки) И обе половины
  выше базы. Иначе — «не подтверждено». Всё остальное — справочно.
• СЕЙЧАС: печатается состояние последних недель — есть ли формация C (и A/B) на последнем баре.
Нужен интернет (Yahoo) → запуск через research.yml.
ПОПРАВКА ДО ПРОГОНА (27.12 ~12:55 UTC, данных ещё не видели): первый запуск — Yahoo query2 ответил 429 четыре раза.
Добавлены запасные пути к тем же данным: query1, yfinance (curl_cffi), Stooq kc.f. Правила A/B/C и замеры не тронуты."""
import os, sys, json, time, random, urllib.request, datetime as dt
import numpy as np
sys.stdout.reconfigure(line_buffering=True)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
CSV = ROOT + '/data/research/coffee_kc_daily.csv'


def _yahoo_chart(host):
    raw = urllib.request.urlopen(urllib.request.Request(
        f'https://{host}/v8/finance/chart/KC%3DF?range=max&interval=1d&includePrePost=false', headers=UA), timeout=30).read()
    r = json.loads(raw)['chart']['result'][0]; q = r['indicators']['quote'][0]; rows = []
    for i, t in enumerate(r['timestamp']):
        o, h, l, c, v = (q[x][i] for x in ('open', 'high', 'low', 'close', 'volume'))
        if None in (o, h, l, c): continue
        rows.append((time.strftime('%Y-%m-%d', time.gmtime(t)), o, h, l, c, v or 0))
    return rows


def _yfinance():
    import subprocess
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'yfinance'], check=False)
    import yfinance as yf
    df = yf.Ticker('KC=F').history(period='max', interval='1d', auto_adjust=False)
    return [(i.strftime('%Y-%m-%d'), float(r.Open), float(r.High), float(r.Low), float(r.Close), float(r.Volume or 0))
            for i, r in df.iterrows() if r.Close == r.Close]


def _stooq():
    raw = urllib.request.urlopen(urllib.request.Request('https://stooq.com/q/d/l/?s=kc.f&i=d', headers=UA), timeout=30).read().decode()
    if not raw.startswith('Date'): raise ValueError('stooq: не CSV')
    rows = []
    for l in raw.splitlines()[1:]:
        a = l.split(',')
        if len(a) >= 6: rows.append((a[0], float(a[1]), float(a[2]), float(a[3]), float(a[4]), float(a[5] or 0)))
    return rows


def load():
    rows = None
    for name, fn in (('query1', lambda: _yahoo_chart('query1.finance.yahoo.com')), ('query2', lambda: _yahoo_chart('query2.finance.yahoo.com')),
                     ('yfinance', _yfinance), ('query1-повтор', lambda: _yahoo_chart('query1.finance.yahoo.com')), ('stooq', _stooq)):
        try:
            rows = fn()
            if rows and len(rows) > 1000: print('источник:', name); break
            print('  мало строк от', name, len(rows or []))
        except Exception as e:
            print('  не вышло', name, str(e)[:120])
        time.sleep(20)
    if rows:
        with open(CSV, 'w') as f:
            f.write('date,open,high,low,close,volume\n')
            for x in rows: f.write(','.join(str(y) for y in x) + '\n')
        print('KC=F:', len(rows), 'дней', rows[0][0], '…', rows[-1][0])
    elif os.path.exists(CSV):
        print('источники не ответили — беру сохранённый', CSV)
    else:
        sys.exit('нет данных')
    A = [l.strip().split(',') for l in open(CSV).read().splitlines()[1:]]
    D = [a[0] for a in A]; X = np.array([[float(y) for y in a[1:]] for a in A])
    vol = X[:, 4] > 0; s0 = 0
    for i in range(len(D) - 250):
        if vol[i] and vol[i:i + 250].mean() >= .9: s0 = i; break
    return D[s0:], X[s0:]


def weekly(D, X):
    W = {}
    for d, (o, h, l, c, v) in zip(D, X):
        y, w, _ = dt.date.fromisoformat(d).isocalendar(); k = (y, w)
        sd = v if c > o else (-v if c < o else 0)
        if k not in W: W[k] = [d, o, h, l, c, sd]
        else:
            b = W[k]; b[2] = max(b[2], h); b[3] = min(b[3], l); b[4] = c; b[5] += sd
    K = sorted(W); return [W[k][0] for k in K], np.array([W[k][1:] for k in K])


def spikes(d, j, noise, W=24):
    out = []
    for k in range(j - W, j):
        if not (d[k] > 2 * noise and d[k] > 0): continue
        if d[k] < d[max(0, k - 2):k].max(initial=-1e18): continue
        if any(d[k] < d[m] for m in (k + 1, k + 2) if m < j): continue
        out.append(k)
    return out


def signals(d, rule, W=24):
    n = len(d); out = []; cool = -1
    for j in range(W + 30, n):
        if j < cool: continue
        noise = np.median(np.abs(d[j - W:j]))
        if noise <= 0: continue
        sp = spikes(d, j, noise)
        if len(sp) < 3: continue
        s3 = sorted(sorted(sp, key=lambda k: d[k])[-3:]); v = d[s3]
        if not (v[0] > v[1] > v[2]): continue
        g1, g2 = s3[1] - s3[0], s3[2] - s3[1]
        if min(g1, g2) < 3 or min(g1, g2) / max(g1, g2) < .6: continue
        if rule == 'C':
            if not (j - 6 <= s3[2] <= j - 2): continue
        else:
            if j - s3[2] > 6: continue
            line = v[0] + (v[2] - v[0]) * (j - s3[0]) / (s3[2] - s3[0])
            if not (d[j] > line and d[j] > v[2] and d[j] > 2 * noise): continue
        out.append(j); cool = j + 12
    return out


def test(c, sig, H, dirn, seed=7):
    n = len(c); res = {}
    for h in H:
        idx = [j for j in sig if j + h < n]
        r = [dirn * (c[j + h] / c[j] - 1) * 100 for j in idx]
        base = np.array([dirn * (c[j + h] / c[j] - 1) * 100 for j in range(30, n - h)])
        if not r: res[h] = {'n': 0}; continue
        m = float(np.mean(r)); rnd = random.Random(seed + h)
        p = sum(np.mean(rnd.sample(list(base), len(r))) >= m for _ in range(5000)) / 5000
        half = len(r) // 2
        res[h] = {'n': len(r), 'mean': round(m, 2), 'win': round(100 * np.mean(np.array(r) > 0)),
                  'base_mean': round(float(base.mean()), 2), 'base_win': round(100 * float(np.mean(base > 0))),
                  'p': round(p, 4), 'half1': round(float(np.mean(r[:half])), 2) if half else None,
                  'half2': round(float(np.mean(r[half:])), 2)}
    return res


def main():
    D, X = load(); c_d = X[:, 3]; d_d = np.sign(X[:, 3] - X[:, 0]) * X[:, 4]
    WD, WX = weekly(D, X); c_w = WX[:, 3]; d_w = WX[:, 4]
    print('недель:', len(WD), WD[0], '…', WD[-1])
    out = {'rule': __doc__.split('ПРАВИЛА ЗАПИСАНЫ')[1][:200], 'weeks': [WD[0], WD[-1], len(WD)], 'days': [D[0], D[-1], len(D)]}
    for tf, dd, cc, DD, H in (('week', d_w, c_w, WD, (4, 8, 13)), ('day', d_d, c_d, D, (20, 40, 60))):
        for rule, dirn, src in (('A', 1, dd), ('B', -1, -dd), ('C', 1, -dd)):
            sg = signals(src, rule)
            r = test(cc, sg, H, dirn)
            out[f'{tf}_{rule}'] = {'dates': [DD[j] for j in sg], 'res': r}
            print(f'{tf} {rule}: сигналов {len(sg)}', {h: (x.get('n'), x.get('mean'), x.get('win'), x.get('base_mean'), x.get('p'), x.get('half1'), x.get('half2')) for h, x in r.items()})
            print('   даты:', [DD[j] for j in sg][-12:])
    ver = {}
    for rule in ('A', 'C'):
        x = out[f'week_{rule}']['res'].get(8, {})
        ok = x.get('n', 0) >= 5 and x['p'] < .025 and x['half1'] is not None and x['half1'] > x['base_mean'] and x['half2'] > x['base_mean']
        ver[rule] = 'подтверждено' if ok else 'не подтверждено'
    out['verdict'] = ver; print('ВЕРДИКТ (неделя, 8 недель):', ver)
    # сейчас: последние 14 недель дельты и формации на последнем баре (без пробоя — только сама формация)
    n = len(d_w); now = {'last_weeks': [(WD[k], round(float(c_w[k]), 2), int(d_w[k])) for k in range(n - 14, n)]}
    for name, src in (('C_red_shrinking', -d_w), ('A_green_shrinking', d_w)):
        noise = np.median(np.abs(src[n - 24:n])); sp = spikes(src, n, noise)
        top = sorted(sorted(sp, key=lambda k: src[k])[-3:])
        now[name] = {'noise': int(noise), 'spikes': [(WD[k], int(src[k])) for k in top]}
    out['now'] = now; print('СЕЙЧАС:', json.dumps(now, ensure_ascii=False))
    json.dump(out, open(ROOT + '/data/research/coffee_hidden_buyer.json', 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
