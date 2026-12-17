# ОТПЕЧАТКИ ДЕЛЬТЫ (17.12.2026, Shinobi_Di: «возьми на вооружение… маркером отметить зелёный или красный отпечаток»).
# НАБЛЮДЕНИЕ, НЕ СИГНАЛ: на сделки робота и фаворита не влияет (замок З1/З5). Журнал на новых данных — с 16.12.2026.
#
# Правило = «скрытый покупатель» v2 (tools/research/hidden_buyer2.py, проверено на истории 2020–2026: без преимущества,
# ±0,00R на 240 сделках — поэтому только наблюдение) + зеркально «скрытый продавец»:
#  • шум = медиана |дельты| за 24 свечи 4Ч до текущей; всплеск — локальный максимум дельты своего знака (не ниже 2 соседей
#    слева и уже прошедших соседей справа) и больше 2 × шум;
#  • три самых больших всплеска окна 24 свечи по времени СНИЖАЮТСЯ, промежутки ≥ 3 свечей и примерно равны (≥ 0,6);
#  • отпечаток на закрытой свече j: после 3-го всплеска ≤ 6 свечей, дельта j пробивает наклонную по вершинам и выше 3-го
#    всплеска и 2 × шум. Зелёный — покупатель (дельта +), красный — продавец (дельта −). Пауза 12 свечей на сторону.
#  • итог в журнале (как в тесте): вход — открытие следующей свечи, стоп — край формации (24 свечи) ±0,2%, цель 2R,
#    срок 18 свечей (72ч), комиссия 0,055%×2.
import csv, json, os, datetime as dt
W = 24; FW = '2026-12-16'

def detect(d, side):
    """Возвращает [(j, [s1,s2,s3], line)] — тот же код, что на странице (printsFind)."""
    x = [v * side if v is not None else None for v in d]; n = len(x); out = []; cool = -1
    for j in range(W + 2, n):
        if j < cool or x[j] is None: continue
        win = [abs(v) for v in d[j - W:j] if v is not None]
        if len(win) < W: continue
        win.sort(); noise = (win[W // 2 - 1] + win[W // 2]) / 2
        if not x[j] > 2 * noise: continue
        sp = []
        for k in range(j - W, j):
            v = x[k]
            if v is None or v <= 0 or v <= 2 * noise: continue
            if any(x[m] is not None and x[m] > v for m in (k - 2, k - 1)): continue
            if any(m < j and x[m] is not None and x[m] > v for m in (k + 1, k + 2)): continue
            sp.append(k)
        if len(sp) < 3: continue
        s3 = sorted(sorted(sp, key=lambda k: x[k])[-3:]); v = [x[k] for k in s3]
        if not (v[0] > v[1] > v[2]): continue
        g1, g2 = s3[1] - s3[0], s3[2] - s3[1]
        if min(g1, g2) < 3 or min(g1, g2) / max(g1, g2) < 0.6: continue
        if j - s3[2] > 6: continue
        line = v[0] + (v[2] - v[0]) * (j - s3[0]) / (s3[2] - s3[0])
        if not (x[j] > line and x[j] > v[2]): continue
        out.append((j, s3, line * side)); cool = j + 12
    return out

def avg_price(s3, d, h, l, c):
    # 17.12: средняя цена скрытого участника — (H+L+C)/3 свечей-всплесков, взвешенная |дельтой|; та же формула, что printsAvg на странице
    sw = sum(abs(d[k]) for k in s3)
    return round(sum(abs(d[k]) * (h[k] + l[k] + c[k]) / 3 for k in s3) / sw) if sw else None

def run(path='../data/binance_btc_4h.csv'):
    R = [r for r in csv.reader(open(path)) if r and r[0][:2] == '20']
    t = [r[0] for r in R]; o, h, l, c = ([float(r[i]) for r in R] for i in (1, 2, 3, 4))
    d = [2 * float(r[6]) - float(r[5]) for r in R]; n = len(c)
    items = []
    for side in (1, -1):
        for j, s3, line in detect(d, side):
            if t[j][:10] < FW: continue
            it = {'t': t[j], 'side': 'покупатель' if side > 0 else 'продавец', 'spikes': [[t[k], round(d[k] / 1e6, 1)] for k in s3],
                  'line': round(line / 1e6, 1), 'd': round(d[j] / 1e6, 1), 'avg': avg_price(s3, d, h, l, c)}
            if j + 1 < n:
                e = o[j + 1]; ex = (min(l[j - W + 1:j + 1]) * 0.998) if side > 0 else (max(h[j - W + 1:j + 1]) * 1.002)
                R1 = abs(e - ex); tp = e + 2 * R1 * side
                it.update(entry_t=t[j + 1], e=round(e), stop=round(ex), tp=round(tp), status='идёт')
                for k in range(j + 1, min(n, j + 19)):
                    if (l[k] <= ex) if side > 0 else (h[k] >= ex): it.update(status='стоп', r=-1.0, x_t=t[k]); break
                    if (h[k] >= tp) if side > 0 else (l[k] <= tp): it.update(status='цель 2R', r=2.0, x_t=t[k]); break
                else:
                    if j + 18 < n: it.update(status='срок 72ч', r=round((c[j + 18] - e) / R1 * side, 2), x_t=t[j + 18])
                if 'r' in it: it['r'] = round(it['r'] - 0.0011 * e / R1, 2)
            else: it['status'] = 'ждёт следующую свечу'
            items.append(it)
    items.sort(key=lambda z: z['t'])
    done = [z['r'] for z in items if 'r' in z]
    return {'rule': 'скрытый покупатель/продавец v2 — наблюдение, не сигнал', 'from': FW, 'last_bar': t[-1], 'items': items,
            'stats': {'n': len(done), 'wins': sum(1 for r in done if r > 0), 'avgR': round(sum(done) / len(done), 2) if done else None}}

if __name__ == '__main__':
    D = json.load(open('data.json'))
    try: D['prints'] = run()
    except Exception as e: print('отпечатки: нет данных 4Ч Binance —', e); D.setdefault('prints', {'items': [], 'stats': {'n': 0}})
    json.dump(D, open('data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    P = D['prints']; print('отпечатки:', len(P.get('items', [])), 'с', FW, '| закрыто', P.get('stats'))
