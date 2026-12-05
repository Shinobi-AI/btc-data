"""
Робот-сборщик данных BTC (Kairos, 05.12.2026).
Запускается каждую ночь в GitHub Actions и складывает данные в папку data/.
Каждый источник собирается отдельно: если один упал, остальные всё равно сохраняются.
Итог каждого источника пишется в data/status.json — по нему Kairos видит, что сработало.
Ключи берутся только из секретов репозитория (FRED_KEY), в код и в логи не попадают.
"""
import csv, json, os, time, datetime as dt, urllib.request, urllib.parse, re

DATA = 'data'
os.makedirs(DATA, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (btc-data collector; personal research)'}
STATUS = {'run_utc': dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M'), 'sources': {}}


def get(url, tries=3, timeout=30):
    """Скачать URL с повторами; вернуть текст."""
    err = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            err = e
            time.sleep(2 * (k + 1))
    raise err


def jget(url):
    return json.loads(get(url))


def save_csv(name, header, rows):
    """Объединить с уже сохранёнными строками (ключ — первая колонка), записать по порядку."""
    path = os.path.join(DATA, name)
    old = {}
    if os.path.exists(path):
        with open(path) as f:
            rd = csv.reader(f)
            next(rd, None)
            for r in rd:
                if r:
                    old[r[0]] = r
    for r in rows:
        old[str(r[0])] = [str(x) for x in r]
    keys = sorted(old)
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        for k in keys:
            w.writerow(old[k])
    return len(keys), (keys[-1] if keys else None)


def source(name):
    """Декоратор: запуск источника с записью успеха/ошибки в status.json."""
    def wrap(fn):
        def run():
            t0 = time.time()
            try:
                info = fn() or {}
                STATUS['sources'][name] = {'ok': True, **info, 'sec': round(time.time() - t0, 1)}
            except Exception as e:
                STATUS['sources'][name] = {'ok': False, 'error': f'{type(e).__name__}: {str(e)[:200]}'}
        run.__name__ = name
        return run
    return wrap


def day(ts):
    return dt.datetime.utcfromtimestamp(int(ts)).strftime('%Y-%m-%d')


# ---------- 1. Цена BTC: дневные и 4-часовые свечи (Bitstamp, история с 2011) ----------
def bitstamp_ohlc(step, start_ts, limit=1000):
    out = []
    ts = start_ts
    now = time.time()
    while ts < now:
        q = urllib.parse.urlencode({'step': step, 'limit': limit, 'start': int(ts)})
        js = jget(f'https://www.bitstamp.net/api/v2/ohlc/btcusd/?{q}')
        rows = js.get('data', {}).get('ohlc', [])
        if not rows:
            break
        for r in rows:
            out.append([int(r['timestamp']), float(r['open']), float(r['high']), float(r['low']), float(r['close']), float(r['volume'])])
        last = int(rows[-1]['timestamp'])
        if last <= ts:
            break
        ts = last + step
        time.sleep(0.5)
    return out


@source('btc_daily')
def btc_daily():
    path = os.path.join(DATA, 'btc_daily.csv')
    start = dt.datetime(2014, 11, 28).timestamp()
    if os.path.exists(path):  # дальше докачиваем только последние 30 дней (последняя свеча могла быть неполной)
        start = time.time() - 30 * 86400
    rows = bitstamp_ohlc(86400, start)
    n, last = save_csv('btc_daily.csv', ['date', 'open', 'high', 'low', 'close', 'volume_btc'],
                       [[day(r[0])] + r[1:] for r in rows])
    return {'rows': n, 'last': last, 'src': 'Bitstamp BTC/USD'}


@source('btc_4h')
def btc_4h():
    rows = bitstamp_ohlc(14400, time.time() - 120 * 86400)
    n, last = save_csv('btc_4h.csv', ['time_utc', 'open', 'high', 'low', 'close', 'volume_btc'],
                       [[dt.datetime.utcfromtimestamp(r[0]).strftime('%Y-%m-%dT%H')] + r[1:] for r in rows])
    return {'rows': n, 'last': last, 'src': 'Bitstamp BTC/USD'}


# ---------- 2. Деривативы: фандинг и открытый интерес (OKX, запасной — Deribit) ----------
@source('funding')
def funding():
    rows, after = [], ''
    for _ in range(10):  # ~1000 записей по 8 ч ≈ последние 11 месяцев
        js = jget('https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=100' + (f'&after={after}' if after else ''))
        d = js.get('data', [])
        if not d:
            break
        for r in d:
            rows.append([dt.datetime.utcfromtimestamp(int(r['fundingTime']) / 1000).strftime('%Y-%m-%dT%H'), float(r['realizedRate'] or r['fundingRate'])])
        after = d[-1]['fundingTime']
        time.sleep(0.3)
    n, last = save_csv('funding_okx.csv', ['time_utc', 'funding_rate'], rows)
    return {'rows': n, 'last': last, 'src': 'OKX BTC-USDT-SWAP'}


@source('open_interest')
def open_interest():
    js = jget('https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-volume?ccy=BTC&period=1D')
    rows = [[day(int(r[0]) / 1000), float(r[1]), float(r[2])] for r in js.get('data', [])]
    n, last = save_csv('oi_okx_daily.csv', ['date', 'open_interest_usd', 'volume_usd'], rows)
    return {'rows': n, 'last': last, 'src': 'OKX rubik (все контракты BTC)'}


@source('long_short')
def long_short():
    js = jget('https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio?ccy=BTC&period=1D')
    rows = [[day(int(r[0]) / 1000), float(r[1])] for r in js.get('data', [])]
    n, last = save_csv('long_short_okx_daily.csv', ['date', 'long_short_accounts'], rows)
    return {'rows': n, 'last': last, 'src': 'OKX rubik'}


# ---------- 3. Макро (FRED): доходности, реальная ставка, доллар, ставка ФРС ----------
FRED_SERIES = {
    'DGS10': 'доходность 10-летних США, %',
    'DFII10': 'реальная доходность 10-летних (TIPS), %',
    'DTWEXBGS': 'широкий индекс доллара',
    'DFF': 'эффективная ставка ФРС, %',
    'T10Y2Y': 'спред 10л − 2л, п.п.',
}


@source('fred')
def fred():
    key = os.environ.get('FRED_KEY', '').strip()
    if not key:
        raise RuntimeError('нет секрета FRED_KEY')
    got = {}
    for sid in FRED_SERIES:
        q = urllib.parse.urlencode({'series_id': sid, 'api_key': key, 'file_type': 'json', 'observation_start': '2014-01-01'})
        js = jget(f'https://api.stlouisfed.org/fred/series/observations?{q}')
        rows = [[o['date'], o['value']] for o in js.get('observations', []) if o['value'] not in ('.', '')]
        n, last = save_csv(f'fred_{sid}.csv', ['date', sid], rows)
        got[sid] = last
        time.sleep(0.3)
    return {'series': got, 'src': 'FRED (St. Louis Fed)'}


# ---------- 4. Стейблкоины: общая капитализация (DefiLlama) ----------
@source('stablecoins')
def stablecoins():
    js = jget('https://stablecoins.llama.fi/stablecoincharts/all')
    rows = []
    for r in js:
        v = (r.get('totalCirculatingUSD') or {}).get('peggedUSD')
        if v:
            rows.append([day(r['date']), round(float(v))])
    n, last = save_csv('stablecoins_total.csv', ['date', 'stablecoins_usd'], rows)
    return {'rows': n, 'last': last, 'src': 'DefiLlama'}


# ---------- 5. Потоки спотовых BTC-ETF США (Farside, таблица по дням) ----------
@source('etf_flows')
def etf_flows():
    html = get('https://farside.co.uk/bitcoin-etf-flow-all-data/')
    rows = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
        if len(cells) < 5:
            continue
        try:
            d = dt.datetime.strptime(cells[0], '%d %b %Y').strftime('%Y-%m-%d')
        except ValueError:
            continue
        def num(x):
            x = x.replace(',', '').replace('(', '-').replace(')', '').strip()
            return x if re.fullmatch(r'-?\d+(\.\d+)?', x) else ''
        rows.append([d] + [num(c) for c in cells[1:]])
    if not rows:
        raise RuntimeError('таблица не найдена (сайт мог закрыться от роботов)')
    hdr = None
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S):
        cells = [re.sub(r'<[^>]+>', '', c).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
        if cells and 'IBIT' in cells:
            hdr = ['date'] + cells[1:]
            break
    hdr = hdr or ['date'] + [f'c{i}' for i in range(1, len(rows[0]))]
    n, last = save_csv('etf_flows_farside.csv', hdr, rows)
    return {'rows': n, 'last': last, 'src': 'Farside Investors'}


if __name__ == '__main__':
    for fn in (btc_daily, btc_4h, funding, open_interest, long_short, fred, stablecoins, etf_flows):
        fn()
    with open(os.path.join(DATA, 'status.json'), 'w') as f:
        json.dump(STATUS, f, ensure_ascii=False, indent=1)
    print(json.dumps(STATUS, ensure_ascii=False, indent=1))
