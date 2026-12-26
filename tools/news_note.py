# 26.12.2026 (Shinobi_Di: «какой раз робот присылает, что новостей не было — это правда или что-то случилось? нам нужен результат,
# чтобы люди новости читали»). Когда в выпуск новостей нет — не голое «нет», а честно: с какого времени в лентах тихо и какой
# источник похож на заглохший. Данные: data/news_raw.json (заголовки сборщика, время статьи UTC) и data/news_status.json
# (по каждой ленте: сколько статей отдала, самая свежая, ошибка). Молчит = не открывается, отдала 0 статей или свежей статье
# больше 12 часов на момент последнего сбора.
import json, datetime as dt
try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo('Europe/Amsterdam')
except Exception:
    _TZ = None
_P = lambda u: dt.datetime.strptime(u, '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc)
def _hg(u):
    """UTC 'YYYY-MM-DD HH:MM' → 'ДД.ММ ЧЧ:ММ' по Гааге"""
    try:
        d = _P(u); d = d.astimezone(_TZ) if _TZ else d
        return d.strftime('%d.%m %H:%M')
    except Exception:
        return u
def _pl(n, a, b, c):
    n = abs(n) % 100
    return c if 11 <= n <= 14 else a if n % 10 == 1 else b if 2 <= n % 10 <= 4 else c
def quiet(last, raw='data/news_raw.json', status='data/news_status.json'):
    """строки выпуска, когда новостей с прошлого выпуска (last, UTC) нет"""
    try: R = json.load(open(raw))
    except Exception: R = []
    try: S = json.load(open(status))
    except Exception: S = {}
    lt = max((r['t'] for r in R if r.get('t')), default='')
    k = sum(1 for r in R if r.get('t', '') > last)
    if k:
        out = [f"📰 С прошлого выпуска в лентах {k} {_pl(k, 'заголовок', 'заголовка', 'заголовков')}, но это повторы уже отправленного или они ещё переводятся — в выпуск не попали."]
    else:
        out = ["📰 Новых заголовков с прошлого выпуска нет" + (f": последний вышел {_hg(lt)} по Гааге." if lt else ".")]
    run = S.get('run_utc', ''); bad = []; DT = S.get('detail')
    if not DT:   # старый статус без чисел: видно только ошибки
        DT = {k_: {'err': 1} for k_, v_ in (S.get('feeds') or {}).items() if str(v_).startswith('ошибка')}
    for src, d in DT.items():
        if d.get('err'): bad.append(f"{src} — не открывается")
        elif not d.get('items'): bad.append(f"{src} — лента пустая")
        elif d.get('fresh') and run:
            try:
                if (_P(run) - _P(d['fresh'])).total_seconds() > 12 * 3600: bad.append(f"{src} — свежая статья только от {_hg(d['fresh'])}")
            except Exception: pass
    if bad: out.append("⚠️ Похоже, молчат источники: " + '; '.join(bad) + ".")
    elif run and S.get('detail') and not k: out.append(f"<i>Ленты открываются и отвечают (проверка {_hg(run)}) — просто тихо.</i>")
    return out
