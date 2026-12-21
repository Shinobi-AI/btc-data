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
        out+='<div class="scroll bkch closed"><div class="sc-top"></div><div class="sc-body"><h3 class="bk2"'+inner+'</div><div class="sc-bot"></div></div>'+sep+tail
    return out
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
        pm=re.match(r'^\[часть\] (.+)$',l)
        if pm:out.append(f'<div class="bkpartsep"><span>{inline(pm.group(1))}</span></div>');i+=1;continue
        m=re.match(r'^(#{1,3}) (.*)',l)
        if m:
            n=len(m.group(1));t=inline(m.group(2));g=re.match(r'Глава (\d+)\.',m.group(2))
            idattr=f' id="ch-{g.group(1)}"' if g else ''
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
                    ok=st=='готова';cl={'готова':'ok','пишется':'wip'}.get(st,'off')
                    a=f' onclick="bkOpen(\'ch-{n}\');return false" href="#"' if ok else ''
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
    sc={k:datauri(os.path.join(IMG,f'sc_{k}.webp')) for k in ('top','mid','bot')}
    SND=os.path.join(os.path.dirname(__file__),'..','book','snd')   # 21.12: звуки свитка от Shinobi_Di (open — развернуть, close — свернуть)
    snd={f[:-4]:datauri(os.path.join(SND,f)) for f in sorted(os.listdir(SND)) if f.endswith('.mp3')} if os.path.isdir(SND) else {}
    toc=[]
    for l in txt.split('\n'):
        m=re.match(r'^\| (\d+) \| (.+?) \| (.+?) \|$',l)
        if m:toc.append([int(m.group(1)),m.group(2),m.group(3)])
    D['book']={'html':scrolls(md(txt)),'sc':sc,'snd':snd,'toc':toc,'ready':sum(1 for t in toc if t[2]=='готова'),'chars':len(txt),'src':'book/kodeks.md','built':time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime())}
    json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
    print('книга:',len(txt),'знаков,',txt.count('\n## Глава'),'глав(а), частей',txt.count('\n[часть] '))
