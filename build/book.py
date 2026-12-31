"""20.12.2026: книга «Кодекс ShinobiAI» (Shinobi_Di: «сделай вкладку на сайте и заполняй там книгу»).
Источник — ../book/kodeks.md (простой markdown: #, ##, ###, абзацы, списки, цитаты >, таблицы |, **жирный**, *курсив*).
Превращаем в безопасный HTML (всё экранируется) и кладём в data.json → book. На сигналы не влияет."""
import json,html,re,os,time
SRC=os.path.join(os.path.dirname(__file__),'..','book','kodeks.md')
def inline(s):
    s=html.escape(s,quote=False)
    s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])',r'<i>\1</i>',s)
    return s
def datauri(fp):
    import base64
    mt={'jpg':'image/jpeg','webp':'image/webp','png':'image/png','mp3':'audio/mpeg'}[fp.rsplit('.',1)[1]]
    return f'data:{mt};base64,'+base64.b64encode(open(fp,'rb').read()).decode()
def scrolls(h):
    """каждый раздел ## — отдельный свёрнутый свиток (21.12: пролог и оглавление тоже сворачиваются);
    обложка — свой открытый свиток; разделители частей [часть] стоят между свитками"""
    parts=h.split('<h3 class="bk2"');head=parts[0]
    cv=re.search(r'<figure class="bkf bkcover">.*?</figure>',head,re.S)
    if cv:head=head.replace(cv.group(0),'<div class="scroll sccover"><div class="sc-top"></div><div class="sc-body">'+cv.group(0)+'</div><div class="sc-bot"></div></div>')
    out=head
    for p in parts[1:]:
        inner,sep,tail=p.partition('<div class="bkpartsep">')
        out+='<div class="scroll bkch closed shut"><div class="sc-top"></div><div class="sc-body"><h3 class="bk2"'+inner+'</div><div class="sc-bot"></div></div>'+sep+tail
    return out
def money(v):return '$'+f"{abs(v):,.2f}".replace(',',' ').replace('.',',').replace(',00','')
def ddmm(d):return d[8:10]+'.'+d[5:7]
def trade_svg(t,rows):
    """21.12: график сделки рисуется сборкой сам (дневные свечи, ★ день сигнала, ● вход, ■ выход, пунктир стопа) — без скриншотов и чужих картинок"""
    ix={r['date']:i for i,r in enumerate(rows)}
    if t['d'] not in ix:return ''
    a=max(0,ix.get(t['sd'],ix[t['d']])-5);xe=ix.get(t.get('xd') or '',len(rows)-1);b=min(len(rows)-1,xe+3)
    R=rows[a:b+1];W,H,L,Rm,T,B=360,230,6,74,14,22
    stp=t.get('stp') or t['e'];x=t.get('x') or t['e']
    hi=max(max(r['high'] for r in R),t['e'],stp);lo=min(min(r['low'] for r in R),stp,x)
    pad=(hi-lo)*0.07;hi+=pad;lo-=pad
    n=len(R);cw=(W-L-Rm)/n
    X=lambda i:L+cw*(i+0.5);Y=lambda p:T+(hi-p)/(hi-lo)*(H-T-B)
    M=lambda v:f"{v:,.0f}".replace(',',' ')
    g=[f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='График сделки {html.escape(t['id'])}' font-family='Georgia,serif'>",
       f"<rect width='{W}' height='{H}' rx='10' fill='#f3e6cc' fill-opacity='.55' stroke='#a8835a' stroke-opacity='.6'/>"]
    for i,r in enumerate(R):
        up=r['close']>=r['open'];c='#2f6b3a' if up else '#8b1e1e';xx=X(i)
        g.append(f"<line x1='{xx:.1f}' x2='{xx:.1f}' y1='{Y(r['high']):.1f}' y2='{Y(r['low']):.1f}' stroke='{c}' stroke-width='1.3'/>")
        y1,y2=sorted((Y(r['open']),Y(r['close'])));g.append(f"<rect x='{xx-cw*0.33:.1f}' y='{y1:.1f}' width='{cw*0.66:.1f}' height='{max(1.4,y2-y1):.1f}' fill='{c}'/>")
        if i%3==0:g.append(f"<text x='{xx:.1f}' y='{H-7}' font-size='12' text-anchor='middle' fill='#7a6248'>{ddmm(r['date'])}</text>")
    i0=ix[t['d']]-a;ie=(ix[t['xd']]-a) if t.get('xd') in ix else n-1
    g.append(f"<line x1='{X(i0):.1f}' x2='{W-Rm:.1f}' y1='{Y(t['e']):.1f}' y2='{Y(t['e']):.1f}' stroke='#2f6b3a' stroke-dasharray='2 3' stroke-width='1.2'/>")
    if t.get('stp'):g.append(f"<line x1='{X(i0):.1f}' x2='{W-Rm:.1f}' y1='{Y(stp):.1f}' y2='{Y(stp):.1f}' stroke='#8b1e1e' stroke-dasharray='6 4' stroke-width='1.5'/>")
    if t.get('sd') in ix:
        si=ix[t['sd']]-a;g.append(f"<text x='{X(si):.1f}' y='{Y(R[si]['high'])-6:.1f}' font-size='17' text-anchor='middle' fill='#9a5f0e'>★</text>")
    g.append(f"<circle cx='{X(i0):.1f}' cy='{Y(t['e']):.1f}' r='6' fill='#2f6b3a' stroke='#f3e6cc' stroke-width='2'/>")
    if t.get('x'):g.append(f"<rect x='{X(ie)-6:.1f}' y='{Y(x)-6:.1f}' width='12' height='12' fill='#8b1e1e' stroke='#f3e6cc' stroke-width='2'/>")
    # ярлыки справа, как на бирже
    tags=[(Y(t['e']),'#2f6b3a','вход '+M(t['e']))]
    if t.get('stp'):tags.append((Y(stp),'#8b1e1e',('стоп = выход ' if t.get('x') and abs(x-stp)<1 else 'стоп ')+M(stp)))
    if t.get('x') and abs(x-stp)>=1:tags.append((Y(x),'#5a2a14','выход '+M(x)))
    tags.sort();last=-99
    for y,c,txt in tags:
        y=max(y,last+30);last=y;lab=txt.rsplit(' ',2) if txt.count(' ')>=2 else [txt]
        top,bot=(' '.join(txt.split(' ')[:-2]) if len(txt.split(' '))>2 else txt.split(' ')[0]),' '.join(txt.split(' ')[-2:]) if len(txt.split(' '))>2 else txt.split(' ',1)[1]
        g.append(f"<rect x='{W-Rm+3}' y='{y-13:.1f}' width='{Rm-7}' height='27' rx='4' fill='{c}'/><text x='{W-Rm/2:.1f}' y='{y-2:.1f}' font-size='10.5' text-anchor='middle' fill='#f3e6cc'>{top}</text><text x='{W-Rm/2:.1f}' y='{y+10:.1f}' font-size='11.5' font-weight='700' text-anchor='middle' fill='#f3e6cc'>{bot}</text>")
    g.append('</svg>');return ''.join(g)
def equity_svg(P):
    """21.12: кривая баланса живого счёта с 01.12 — рисуется сама при каждой сборке (пергаментный стиль книги)"""
    E=P.get('eq') or []
    if len(E)<2:return ''
    W,H,L,Rm,T,B=360,170,26,76,16,24;b0=P.get('bal0') or 1000
    vals=[v for _,v in E]+[b0];lo,hi=min(vals),max(vals);pad=max(8,(hi-lo)*0.25);lo-=pad;hi+=pad;n=len(E)
    X=lambda i:L+(W-L-Rm)*i/(n-1);Y=lambda v:T+(hi-v)/(hi-lo)*(H-T-B)
    g=[f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' role='img' aria-label='Баланс живого счёта' font-family='Georgia,serif'>",
       f"<rect width='{W}' height='{H}' rx='10' fill='#f3e6cc' fill-opacity='.55' stroke='#a8835a' stroke-opacity='.6'/>",
       f"<line x1='{L}' x2='{W-Rm}' y1='{Y(b0):.1f}' y2='{Y(b0):.1f}' stroke='#7a6248' stroke-dasharray='4 4' stroke-opacity='.7'/>",
       f"<polyline points='{' '.join(f'{X(i):.1f},{Y(v):.1f}' for i,(d,v) in enumerate(E))}' fill='none' stroke='#3b2414' stroke-width='2.2'/>"]
    di={d:i for i,(d,v) in enumerate(E)}
    for t in P.get('trades') or []:
        if t.get('xd') in di:
            i=di[t['xd']];c='#2f6b3a' if (t.get('pnl') or 0)>0 else '#8b1e1e'
            g.append(f"<rect x='{X(i)-5:.1f}' y='{Y(E[i][1])-5:.1f}' width='10' height='10' fill='{c}' stroke='#f3e6cc' stroke-width='1.5'/>")
    for i in range(0,n,max(1,n//5)):g.append(f"<text x='{X(i):.1f}' y='{H-7}' font-size='10.5' text-anchor='middle' fill='#7a6248'>{ddmm(E[i][0])}</text>")
    last=E[-1][1];cl='#2f6b3a' if last>=b0 else '#8b1e1e'
    ya,yb=Y(b0),Y(last)
    if abs(ya-yb)<30:
        if yb>=ya:yb=ya+30
        else:yb=ya-30
    for y,c,top,bot in ((ya,'#7a6248','старт',money(b0)),(yb,cl,'баланс',money(last))):
        g.append(f"<rect x='{W-Rm+3}' y='{y-13:.1f}' width='{Rm-7}' height='27' rx='4' fill='{c}'/><text x='{W-Rm/2:.1f}' y='{y-2:.1f}' font-size='10.5' text-anchor='middle' fill='#f3e6cc'>{top}</text><text x='{W-Rm/2:.1f}' y='{y+10:.1f}' font-size='11.5' font-weight='700' text-anchor='middle' fill='#f3e6cc'>{bot}</text>")
    g.append('</svg>');return f"<figure class='bkf'>{''.join(g)}<figcaption>Баланс счёта с {ddmm(P.get('start') or E[0][0])}. ■ — закрытая сделка. Рисуется сам при каждой сборке.</figcaption></figure>"
def trades_html(D):
    """30.12.2026: старт альфы — счёт с $1000 заново; тестовый счёт 01–29.12 показан ниже отдельно, ничего не спрятано"""
    P=D.get('paper_pf') or {};Q=D.get('paper_pf_pre') or {}
    h='<p><b>Альфа с 30 декабря 2026.</b> Счёт робота начат заново: $1000, правила те же.</p>'+_trades_html(D,P,'Поединок')
    if Q.get('trades'):h+='<p><b>Тесты до альфы, 1–29 декабря.</b> Этот счёт закрыт и больше не меняется. В зачёт живых сделок он не идёт, но и не спрятан.</p>'+_trades_html(D,Q,'Тестовый поединок')
    return h
def _trades_html(D,P,NAME):
    """карточки закрытых сделок живого счёта Kairos (data.json → paper_pf.trades) + мои заметки из book/trades.json"""
    import csv
    TT=P.get('trades') or []
    if not TT:return '<p><i>Закрытых сделок пока нет.</i></p>'
    rows=[dict(date=r['date'],open=float(r['open']),high=float(r['high']),low=float(r['low']),close=float(r['close'])) for r in csv.DictReader(open(os.path.join(os.path.dirname(__file__),'..','data','btc_daily.csv'))) if r.get('close')]
    try:notes=json.load(open(os.path.join(os.path.dirname(__file__),'..','book','trades.json'),encoding='utf-8'))
    except Exception:notes={}
    NM={'C':'C','E':'E','T3':'T3','O':'O'};out=[]
    # 21.12: ранги за успешные поединки (Shinobi_Di: «ранги после успешных сделок присваиваем»); пороги 3/6/9 — решение Kairos, можно поменять
    W=sum(1 for t in TT if (t.get('pnl') or 0)>0)
    RK=[(9,'Кэнсэй'),(6,'Самурай'),(3,'Ронин'),(0,'Асигару')];rk=next(n for m,n in RK if W>=m);nx=[(m,n) for m,n in reversed(RK) if m>W]
    out.append(equity_svg(P))
    out.append(f"<div class='bkrank'><span>Ранг Kairos</span><b>{rk}</b><i>успешных поединков {W} · всего {len(TT)} из 15"+(f" · до ранга «{nx[0][1]}» — {nx[0][0]-W}" if nx else '')+"</i></div>")
    for k,t in enumerate(TT,1):
        side='LONG' if t['dir']>0 else 'SHORT';pn=t.get('pnl') or 0;b0=t.get('be') or P.get('bal0') or 1000
        cl='up' if pn>0 else 'dn' if pn<0 else ''
        pct=(t['x']/t['e']-1)*100*t['dir'] if t.get('x') else 0
        how={'стоп':'по стопу','срок':'по сроку'}.get(t.get('how'),t.get('how') or '')
        pf=lambda v,d=1:('+' if v>0 else '−' if v<0 else '')+f"{abs(v):.{d}f}".replace('.',',')+'%'
        sg='+' if pn>0 else '−' if pn<0 else ''
        g=[('Сигнал',f"{ddmm(t['sd'])} · {html.escape(t.get('why',''))}"),('Вход',f"{ddmm(t['d'])} по закрытию · {money(t['e'])}"),
           ('Стоп',f"{money(t['stp'])} ({pf((t['stp']/t['e']-1)*100)})" if t.get('stp') else '—'),
           ('Выход',f"{ddmm(t['xd'])} {how} · {money(t['x'])} ({pf(pct)})" if t.get('x') else 'открыта'),
           ('Результат',f"<span class='{cl}'>{sg}{money(pn)}</span> ({pf(pn/b0*100,2)} счёта)"),
           ('Баланс',money(t.get('bal') or 0))]
        note=notes.get(t['id'])
        # 21.12: Shinobi_Di: «поражения не было — спасла броня и искусное владение собой»; стоп — это броня, а не поражение
        res="<span class='up'>✓ победа</span>" if pn>0 else ("<span class='dn'>🛡 броня выдержала</span>" if t.get('how')=='стоп' else "<span class='dn'>⏳ отход по сроку</span>")
        out.append(f"<div class='bktr'><div class='bktr-h'>{NAME} №{k} · {res} · <b>{NM.get(t.get('src'),t.get('src',''))}★ {side}</b> · <span class='{cl}'>{'+' if pn>0 else '−' if pn<0 else ''}{money(pn)}</span></div>"
                   +f"<figure class='bkf bktr-f'>{trade_svg(t,rows)}<figcaption>★ день сигнала · ● вход · ■ выход. График рисует сборка сама.</figcaption></figure>"
                   +"<div class='bktr-g'>"+''.join(f"<span>{a}</span><b>{v}</b>" for a,v in g)+"</div>"
                   +(f"<p class='bktr-k'><i>Kairos: {inline(note)}</i></p>" if note else '')+f"<div class='bktr-id'>{html.escape(t['id'])} · правила {html.escape(t.get('rv',''))}</div></div>")
    return ''.join(out)
def md(text):
    out=[];L=text.split('\n');i=0
    while i<len(L):
        l=L[i].rstrip()
        if not l:i+=1;continue
        im=re.match(r'^!\[(.*?)\]\((book/img/[\w.-]+\.(svg|jpg|webp))\)$',l)
        if im:
            fp=os.path.join(os.path.dirname(__file__),'..',im.group(2))
            if im.group(3)=='svg':body=open(fp,encoding='utf-8').read()
            else:body=f'<img alt="{html.escape(im.group(1))}" src="{datauri(fp)}">'
            cover='cover.' in im.group(2)
            cap=f'<figcaption>{inline(im.group(1))}</figcaption>' if im.group(1) and not cover else ''
            out.append(f'<figure class="{"bkf bkcover" if cover else "bkf"}">{body}{cap}</figure>');i+=1;continue
        em=re.match(r'^\[строка\] (.+)$',l)   # 31.12 (312): строка-изречение в начале главы; обычный <p>, поэтому её читает и голос
        if em:out.append(f'<p class="bkep" style="margin:4px auto 20px;max-width:21em;text-align:center;font:italic 600 1.13em/1.5 Georgia,serif;color:#6b1d14">{inline(em.group(1))}</p>');i+=1;continue
        if l.strip()=='[сделки робота]':out.append('<!--TRADES-->');i+=1;continue
        pm=re.match(r'^\[часть\] (.+)$',l)
        if pm:out.append(f'<div class="bkpartsep"><span>{inline(pm.group(1))}</span></div>');i+=1;continue
        m=re.match(r'^(#{1,3}) (.*)',l)
        if m:
            n=len(m.group(1));t=inline(m.group(2));g=re.match(r'Глава (\d+)\.',m.group(2))
            idattr=f' id="ch-{g.group(1)}"' if g else (' id="ch-app"' if m.group(2).startswith('Приложение') else '')   # 22.12: приложение — свой якорь
            out.append(f'<h{n+1} class="bk{n}"{idattr}>{t}</h{n+1}>');i+=1;continue
        if l.startswith('|'):
            rows=[]
            while i<len(L) and L[i].startswith('|'):
                c=[x.strip() for x in L[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'-+',x) for x in c):rows.append(c)
                i+=1
            if rows[0]==['№','Глава','Статус']:          # оглавление: готовые главы — ссылки, остальные — неактивные
                h='<div class="bktoc">'
                for n,t,st in rows[1:]:
                    if not n:h+=f'<div class="bkpart">{inline(t)}</div>';continue
                    ok=st in('готова','пишется') or f'\n## Глава {n}.' in text;cl={'готова':'ok','пишется':'wip'}.get(st,'off')   # 28.12 (262): запечатанный свиток (глава 14) — ссылка есть, строка по-прежнему «off» со счётчиком сделок
                    tgt='app' if n=='П' else n                  # 22.12: строка «П» ведёт в приложение
                    a=f' onclick="bkOpen(\'ch-{tgt}\');return false" href="#"' if ok else ''
                    tag='a' if ok else 'div'
                    h+=f'<{tag} class="bkrow {"" if ok else "bkoff"}"{a}><span class="bkn">{inline(n)}</span><span class="bkname">{inline(t)}</span><span class="bkst {cl}">{inline(st)}</span></{tag}>'
                out.append(h+'</div>');continue
            h='<table class="bkt"><thead><tr>'+''.join(f'<th>{inline(x)}</th>' for x in rows[0])+'</tr></thead><tbody>'
            h+=''.join('<tr>'+''.join(f'<td>{inline(x)}</td>' for x in r)+'</tr>' for r in rows[1:])+'</tbody></table>'
            out.append(h);continue
        if l.startswith('> '):
            q=[]
            while i<len(L) and L[i].startswith('> '):q.append(inline(L[i][2:]));i+=1
            out.append('<blockquote>'+'<br>'.join(q)+'</blockquote>');continue
        if re.match(r'^(- |\d+\. )',l):
            tag='ol' if re.match(r'^\d+\. ',l) else 'ul';it=[]
            while i<len(L) and re.match(r'^(- |\d+\. )',L[i]):it.append(inline(re.sub(r'^(- |\d+\. )','',L[i])));i+=1
            out.append(f'<{tag}>'+''.join(f'<li>{x}</li>' for x in it)+f'</{tag}>');continue
        p=[]
        while i<len(L) and L[i].strip() and not re.match(r'^(#|\||> |- |\d+\. |!\[)',L[i]):p.append(inline(L[i].strip()));i+=1
        out.append('<p>'+' '.join(p)+'</p>')
    return '\n'.join(out)
if __name__=='__main__':
    txt=open(SRC,encoding='utf-8').read()
    D=json.load(open('data.json'))
    IMG=os.path.join(os.path.dirname(__file__),'..','book','img')
    sc={k:datauri(os.path.join(IMG,f'sc_{k}.webp')) for k in ('top','mid','bot','seal','roll')}   # 26.12 (190): roll — развёртка верхнего рулона; capl/capr больше не нужны
    sc.update({k:datauri(os.path.join(IMG,f'sc_{k}.png')) for k in ('dm1','dm2','dm3')})   # 26.12 (188): карты складок для изгиба бумаги
    SND=os.path.join(os.path.dirname(__file__),'..','book','snd')   # 21.12: звуки свитка от Shinobi_Di (open — развернуть, close — свернуть)
    snd={f[:-4]:datauri(os.path.join(SND,f)) for f in sorted(os.listdir(SND)) if f.endswith('.mp3')} if os.path.isdir(SND) else {}
    toc=[]
    for l in txt.split('\n'):
        m=re.match(r'^\| (\d+) \| (.+?) \| (.+?) \|$',l)
        if m:toc.append([int(m.group(1)),m.group(2),m.group(3)])
    body=md(txt).replace('<!--TRADES-->',trades_html(D))
    # 21.12: голос Kairos — файл главы подключаем, только если он озвучен по этому же тексту (хэш совпал); иначе страница читает голосом телефона
    import voice_text
    try:VX=json.load(open(os.path.join(os.path.dirname(__file__),'..','book','voice','index.json'),encoding='utf-8'))
    except Exception:VX={}
    voice={c['key']:{k:VX[c['key']][k] for k in ('f','d','tl')} for c in voice_text.chapters(body) if VX.get(c['key'],{}).get('h')==c['hash']}
    # 24.12 (129): пока глава переозвучивается, играет её прежняя запись голосом Kairos, а не синтезатор; подсветки нет (tl пуст), old=1
    for c in voice_text.chapters(body):
        ov=VX.get(c['key'])
        if c['key'] not in voice and ov and ov.get('f') and os.path.exists(os.path.join(os.path.dirname(__file__),'..',ov['f'])):
            voice[c['key']]={'f':ov['f'],'d':ov.get('d'),'tl':[],'old':1}
    D['book']={'html':scrolls(body),'voice':voice,'sc':sc,'snd':snd,'toc':toc,'ready':sum(1 for t in toc if t[2]=='готова'),'chars':len(txt),'src':'book/kodeks.md','built':time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime())}
    json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
    print('книга:',len(txt),'знаков,',txt.count('\n## Глава'),'глав(а), частей',txt.count('\n[часть] '),'· голос Kairos:',sum(1 for v in voice.values() if not v.get('old')),'глав, прежней записью:',sum(1 for v in voice.values() if v.get('old')))
