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
def md(text):
    out=[];L=text.split('\n');i=0
    while i<len(L):
        l=L[i].rstrip()
        if not l:i+=1;continue
        im=re.match(r'^!\[(.*?)\]\((book/img/[\w.-]+\.svg)\)$',l)
        if im:
            fp=os.path.join(os.path.dirname(__file__),'..',im.group(2))
            svg=open(fp,encoding='utf-8').read()
            cls='bkf bkcover' if im.group(2).endswith('cover.svg') else 'bkf'
            cap=f'<figcaption>{inline(im.group(1))}</figcaption>' if im.group(1) and 'cover' not in im.group(2) else ''
            out.append(f'<figure class="{cls}">{svg}{cap}</figure>');i+=1;continue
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
                    ok=st=='готова';cl={'готова':'ok','пишется':'wip'}.get(st,'off')
                    a=f' onclick="var e=document.getElementById(\'ch-{n}\');if(e)e.scrollIntoView({{behavior:\'smooth\'}});return false" href="#"' if ok else ''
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
    D['book']={'html':md(txt),'chars':len(txt),'src':'book/kodeks.md','built':time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime())}
    json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
    print('книга:',len(txt),'знаков,',txt.count('\n## Глава'),'глав(а)')
