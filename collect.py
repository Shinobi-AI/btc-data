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
    # кредит и стресс — аналог «Игры на понижение» (2008): кто перестаёт платить
    'BAMLH0A0HYM2': 'спред мусорных облигаций США (ICE BofA HY OAS), п.п.',
    'NFCI': 'индекс финансовых условий (Чикаго ФРБ), выше 0 = туже',
    'STLFSI4': 'индекс финансового стресса (Сент-Луис ФРБ)',
    'ICSA': 'первичные заявки на пособие по безработице, недельные',
    'DRCCLACBS': 'просрочка по кредитным картам, % (квартал)',
    # чистая ликвидность ФРС (13.12.2026, исследование): баланс − счёт казначейства − обратное РЕПО
    'WALCL': 'баланс ФРС, млн $ (недельный)',
    'WTREGEN': 'счёт казначейства в ФРС (TGA), млрд $ (недельный)',
    'RRPONTSYD': 'обратное РЕПО ФРС, млрд $ (дневной)',
    'M2SL': 'денежная масса M2, млрд $ (месяц)',
}


@source('fred')
def fred():
    key = os.environ.get('FRED_KEY', '').strip()
    if not key:
        raise RuntimeError('нет секрета FRED_KEY')
    got = {}
    for sid in FRED_SERIES:
        q = urllib.parse.urlencode({'series_id': sid, 'api_key': key, 'file_type': 'json', 'observation_start': '2012-01-01'})
        try:
            js = jget(f'https://api.stlouisfed.org/fred/series/observations?{q}')
        except Exception as e:
            got[sid] = 'ошибка: ' + str(e)[:60]
            continue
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


# ---------- 6. Настоящая дельта: спот и фьючерсы Binance (архив data.binance.vision) ----------
# Дельта = покупки по рынку (taker buy) − продажи по рынку = 2·taker_buy − объём. Гипотеза Shinobi_Di 01.12.2026:
# расхождение спотовой и фьючерсной дельты (спот покупает + фьючерсы продают = тихий набор; наоборот = рост на плече).
import io, zipfile
def binance_archive(market, months_from):
    """Дневные свечи BTCUSDT из архива Binance: месячные zip + дневные zip за текущий месяц."""
    base = 'https://data.binance.vision/data/' + ('spot' if market == 'spot' else 'futures/um')
    out = {}
    def take(url):
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
        for line in z.read(z.namelist()[0]).decode().splitlines():
            c = line.split(',')
            if not c[0].isdigit():
                continue
            ts = int(c[0]); ts = ts // 1000 if ts > 1e14 else ts  # новые архивы спота — в микросекундах
            out[day(ts / 1000)] = [float(c[5]), float(c[9]), float(c[7]), float(c[10])]  # объём BTC, taker buy BTC, объём $, taker buy $
    y, m = months_from
    today = dt.date.today()
    while (y, m) < (today.year, today.month):
        try: take(f'{base}/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{y}-{m:02d}.zip')
        except Exception: pass
        m += 1
        if m > 12: y, m = y + 1, 1
    d = dt.date(today.year, today.month, 1)
    while d < today:
        try: take(f'{base}/daily/klines/BTCUSDT/1d/BTCUSDT-1d-{d.isoformat()}.zip')
        except Exception: pass
        d += dt.timedelta(days=1)
    return out

@source('delta')
def delta():
    path = os.path.join(DATA, 'delta_binance_daily.csv')
    full = not os.path.exists(path)
    t = dt.date.today() - dt.timedelta(days=62)
    sp = binance_archive('spot', (2017, 8) if full else (t.year, t.month))
    fu = binance_archive('fut', (2019, 9) if full else (t.year, t.month))
    rows = []
    for d in sorted(set(sp) | set(fu)):
        s = sp.get(d); f = fu.get(d)
        rows.append([d,
                     round(s[2]) if s else '', round(2 * s[3] - s[2]) if s else '',
                     round(f[2]) if f else '', round(2 * f[3] - f[2]) if f else ''])
    if not rows:
        raise RuntimeError('архив Binance не ответил')
    n, last = save_csv('delta_binance_daily.csv', ['date', 'spot_vol_usd', 'spot_delta_usd', 'fut_vol_usd', 'fut_delta_usd'], rows)
    return {'rows': n, 'last': last, 'src': 'Binance data.binance.vision (BTCUSDT спот и USDT-фьючерс)'}


# ---------- 7. Сеть Bitcoin: реализованная цена, MVRV, хешрейт, доход майнеров (Coin Metrics Community, бесплатно) ----------
CM_METRICS = ['PriceUSD', 'CapMrktCurUSD', 'CapRealUSD', 'CapMVRVCur', 'SplyCur', 'HashRate', 'RevUSD', 'IssTotUSD', 'FeeTotUSD', 'AdrActCnt', 'TxTfrValAdjUSD']


@source('coinmetrics')
def coinmetrics():
    got, cols = {}, {}
    for m in CM_METRICS:
        url = ('https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=' + m +
               '&frequency=1d&start_time=2012-01-01&page_size=10000')
        n = 0
        try:
            while url:
                js = jget(url)
                for r in js.get('data', []):
                    v = r.get(m)
                    if v not in (None, ''):
                        cols.setdefault(r['time'][:10], {})[m] = v
                        n += 1
                url = js.get('next_page_url')
                time.sleep(0.4)
            got[m] = n
        except Exception as e:
            got[m] = 'нет: ' + str(e)[:60]
    ok = [m for m in CM_METRICS if isinstance(got.get(m), int) and got[m] > 0]
    if not ok:
        raise RuntimeError('Coin Metrics не ответил: ' + json.dumps(got, ensure_ascii=False)[:150])
    rows = [[d] + [cols[d].get(m, '') for m in ok] for d in sorted(cols)]
    n, last = save_csv('coinmetrics_btc.csv', ['date'] + ok, rows)
    miss = [m for m in CM_METRICS if m not in ok]   # 13.12 (аудит GPT): ok — значит источник ответил; complete — пришли ВСЕ показатели
    return {'rows': n, 'last': last, 'metrics': got, 'src': 'Coin Metrics Community API', 'complete': not miss, 'missing': miss}


# ---------- 8. Майнеры: хешрейт и сложность (mempool.space) ----------
@source('hashrate')
def hashrate():
    js = jget('https://mempool.space/api/v1/mining/hashrate/all')
    rows = [[day(r['timestamp']), round(float(r['avgHashrate']) / 1e18, 3)] for r in js.get('hashrates', [])]
    n, last = save_csv('hashrate_mempool.csv', ['date', 'hashrate_ehs'], rows)
    diff = [[day(r['time'] if 'time' in r else r['timestamp']), r.get('difficulty')] for r in js.get('difficulty', [])]
    if diff:
        save_csv('difficulty_mempool.csv', ['date', 'difficulty'], diff)
    return {'rows': n, 'last': last, 'src': 'mempool.space'}


# ---------- 9. Первые публикации NFCI и пособий (ALFRED, output_type=4) — проверка, не помогают ли нам поздние пересмотры ----------
@source('fred_first')
def fred_first():
    key = os.environ.get('FRED_KEY', '').strip()
    if not key:
        raise RuntimeError('нет секрета FRED_KEY')
    got = {}
    for sid in ('NFCI', 'ICSA'):
        q = urllib.parse.urlencode({'series_id': sid, 'api_key': key, 'file_type': 'json', 'observation_start': '2012-01-01',
                                    'realtime_start': '2012-01-01', 'realtime_end': '9999-12-31', 'output_type': 4})
        js = jget(f'https://api.stlouisfed.org/fred/series/observations?{q}')
        rows = []
        for o in js.get('observations', []):
            v = o.get('value') or o.get(sid + '_' + o.get('realtime_start', '').replace('-', ''), '')
            vals = [x for k, x in o.items() if k not in ('date', 'realtime_start', 'realtime_end') and x not in ('.', '')]
            if vals:
                rows.append([o['date'], vals[0], o.get('realtime_start', '')])
        n, last = save_csv(f'fred_{sid}_first.csv', ['date', sid, 'published'], rows)
        got[sid] = {'rows': n, 'last': last}
        time.sleep(0.3)
    return {'series': got, 'src': 'ALFRED (FRED, первые публикации)'}


# ---------- 10. Плечо Binance по дням: открытый интерес, лонг/шорт топ-трейдеров, агрессия (data.binance.vision/metrics, с 12.2021) ----------
# и фандинг с 2019 (monthly/fundingRate). Данные биржевые, задним числом не пересчитываются.
@source('binance_lev')
def binance_lev():
    base = 'https://data.binance.vision/data/futures/um'
    path = os.path.join(DATA, 'binance_metrics_daily.csv')
    have = {}
    if os.path.exists(path):
        with open(path) as f:
            r = csv.reader(f); next(r, None)
            for x in r:
                if x: have[x[0]] = x
    d = dt.date(2021, 12, 1); today = dt.date.today(); got = 0
    while d < today:
        k = d.isoformat()
        if k not in have or d >= today - dt.timedelta(days=3):
            try:
                req = urllib.request.Request(f'{base}/daily/metrics/BTCUSDT/BTCUSDT-metrics-{k}.zip', headers=UA)
                with urllib.request.urlopen(req, timeout=30) as rr:
                    z = zipfile.ZipFile(io.BytesIO(rr.read()))
                L = [l.split(',') for l in z.read(z.namelist()[0]).decode().splitlines()[1:] if l]
                if L:
                    last = L[-1]   # срез на конец дня (последние 5 минут)
                    # create_time,symbol,sum_open_interest,sum_open_interest_value,count_toptrader_long_short_ratio,sum_toptrader_long_short_ratio,count_long_short_ratio,sum_taker_long_short_vol_ratio
                    tk = [float(x[7]) for x in L if len(x) > 7 and x[7]]
                    have[k] = [k, last[2], last[3], last[4], last[5], last[6], round(sum(tk) / len(tk), 4) if tk else '']
                    got += 1
            except Exception:
                pass
        d += dt.timedelta(days=1)
    rows = [have[k] for k in sorted(have)]
    n, lastd = save_csv('binance_metrics_daily.csv', ['date', 'oi_btc', 'oi_usd', 'top_ls_accounts', 'top_ls_positions', 'all_ls_accounts', 'taker_buy_sell_ratio_avg'], rows)
    # фандинг: месячные архивы, сумма за день
    fr = {}
    y, m = 2019, 9
    while (y, m) <= (today.year, today.month):
        for url in (f'{base}/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{y}-{m:02d}.zip',):
            try:
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=30) as rr:
                    z = zipfile.ZipFile(io.BytesIO(rr.read()))
                for l in z.read(z.namelist()[0]).decode().splitlines():
                    c = l.split(',')
                    if not c[0].isdigit(): continue
                    dd = day(int(c[0]) / 1000); fr[dd] = fr.get(dd, 0) + float(c[2])
            except Exception:
                pass
        m += 1
        if m > 12: y, m = y + 1, 1
    nf, lf = save_csv('binance_funding_daily.csv', ['date', 'funding_day'], [[k, round(v, 6)] for k, v in sorted(fr.items())])
    return {'rows': n, 'last': lastd, 'new': got, 'funding_rows': nf, 'funding_last': lf, 'src': 'Binance data.binance.vision (metrics, fundingRate)'}


# ---------- 11. Премия Coinbase: цена BTC-USD на Coinbase против BTCUSDT на Binance (спрос из США) ----------
@source('coinbase')
def coinbase():
    out = {}
    end = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = dt.datetime(2015, 7, 20, tzinfo=dt.timezone.utc)
    t = start
    while t < end:
        t2 = min(end, t + dt.timedelta(days=299))
        url = f'https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=86400&start={t.isoformat()}&end={t2.isoformat()}'
        try:
            for c in jget(url):
                out[day(c[0])] = c[4]
        except Exception:
            pass
        t = t2; time.sleep(0.35)
    if not out:
        raise RuntimeError('Coinbase не ответил')
    n, last = save_csv('coinbase_daily.csv', ['date', 'close_usd'], [[k, out[k]] for k in sorted(out)])
    return {'rows': n, 'last': last, 'src': 'Coinbase Exchange API'}


# ---------- 8. 4Ч спот Binance с покупками по рынку — для «отпечатков» дельты (17.12.2026, Shinobi_Di) ----------
# Открытый API данных спота (data-api.binance.vision доступен с GitHub, в отличие от api/fapi). Только закрытые свечи.
@source('binance_4h')
def binance_4h():
    js = jget('https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=4h&limit=1000')
    now = time.time() * 1000
    rows = [[dt.datetime.utcfromtimestamp(int(k[0]) / 1000).strftime('%Y-%m-%dT%H'), float(k[1]), float(k[2]), float(k[3]), float(k[4]),
             round(float(k[7])), round(float(k[10]))] for k in js if int(k[6]) < now]
    if not rows:
        raise RuntimeError('Binance data-api не ответил')
    n, last = save_csv('binance_btc_4h.csv', ['time_utc', 'open', 'high', 'low', 'close', 'quote_vol_usd', 'taker_buy_quote_usd'], rows)
    return {'rows': n, 'last': last, 'src': 'Binance спот BTCUSDT 4Ч (data-api.binance.vision)'}


if __name__ == '__main__':
    for fn in (btc_daily, btc_4h, binance_4h, funding, open_interest, long_short, fred, stablecoins, etf_flows, delta, coinmetrics, hashrate, fred_first, binance_lev, coinbase):
        fn()
    with open(os.path.join(DATA, 'status.json'), 'w') as f:
        json.dump(STATUS, f, ensure_ascii=False, indent=1)
    print(json.dumps(STATUS, ensure_ascii=False, indent=1))
