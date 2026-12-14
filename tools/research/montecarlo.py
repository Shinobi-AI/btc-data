# МОНТЕ-КАРЛО ФАВОРИТА (14.12.2026, по аудиту Gemini: «не рассыплется ли портфель при другом порядке убытков»).
# Берём сделки реплея фаворита (replay.PF, тот же движок pf_engine, проскальзывание 0,2%) как доли баланса на входе
# (f = pnl / be) и 10 000 раз: (1) перемешиваем порядок, (2) тянем с возвращением (бутстрэп).
# Считаем просадку по закрытым сделкам, итог и самую длинную серию убытков. Правила не меняет — только исследование.
# Ограничение: сделки, открытые одновременно, считаются по очереди; просадка — по закрытым, а не внутри дня.
import json,random,sys
D=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'build/data.json'))
T=D['replay']['PF']['trades'];f=[t['pnl']/t['be'] for t in T if t.get('be')]
def run(seq):
  b=1.0;pk=1.0;dd=0;s=0;ms=0
  for x in seq:
    b*=1+x;pk=max(pk,b);dd=max(dd,1-b/pk)
    s=s+1 if x<=0 else 0;ms=max(ms,s)
  return b,dd,ms
def q(a,p):a=sorted(a);return a[min(len(a)-1,int(p*len(a)))]
random.seed(7);N=10000
base=run(f)
print(f"сделок {len(f)}, побед {sum(x>0 for x in f)}, как было: итог ×{base[0]:.2f}, просадка {base[1]*100:.1f}%, серия убытков {base[2]}")
for name,gen in (('перемешивание',lambda:random.sample(f,len(f))),('бутстрэп',lambda:[random.choice(f) for _ in f])):
  R=[run(gen()) for _ in range(N)]
  B=[r[0] for r in R];DD=[r[1] for r in R];MS=[r[2] for r in R]
  print(f"{name}: просадка медиана {q(DD,.5)*100:.1f}% · 95% {q(DD,.95)*100:.1f}% · 99% {q(DD,.99)*100:.1f}% · худшая {max(DD)*100:.1f}%"
        f" | серия убытков медиана {q(MS,.5)} · 95% {q(MS,.95)} · макс {max(MS)}"
        f" | итог ×: 5% {q(B,.05):.2f} · медиана {q(B,.5):.2f} · в минусе {sum(b<1 for b in B)/N*100:.1f}%")

# --- 14.12 (по аудиту Gemini): прибыль без лучших сделок и блочный бутстрэп (серии убытков в плохой фазе рынка)
fs=sorted(f,reverse=True)
for k in (1,3,5,10):
  r=run([x for x in f if x not in fs[:k]]) if k else base
  print(f"без {k:2} лучших: итог ×{r[0]:.2f} ({(r[0]-1)*100:+.0f}%), просадка {r[1]*100:.1f}%")
top5=sum(fs[:5]);print(f"5 лучших сделок дали {top5*100:.0f}% к балансу (по сумме долей); всего {sum(f)*100:.0f}%")
for L in (5,10):
  R=[]
  for _ in range(N):
    seq=[]
    while len(seq)<len(f):
      i=random.randrange(0,len(f)-L+1);seq+=f[i:i+L]
    R.append(run(seq[:len(f)]))
  B=[r[0] for r in R];DD=[r[1] for r in R];MS=[r[2] for r in R]
  print(f"блоки по {L}: просадка медиана {q(DD,.5)*100:.1f}% · 95% {q(DD,.95)*100:.1f}% · 99% {q(DD,.99)*100:.1f}% · худшая {max(DD)*100:.1f}%"
        f" | серия убытков 95% {q(MS,.95)} · макс {max(MS)} | итог ×: 5% {q(B,.05):.2f} · медиана {q(B,.5):.2f} · в минусе {sum(b<1 for b in B)/N*100:.1f}%")
# по системам: вклад каждой
import collections
c=collections.defaultdict(list)
for t in T:
  if t.get('be'):c[t['src']].append(t['pnl']/t['be'])
for k,v in sorted(c.items()):print(f"{k}: сделок {len(v)}, сумма {sum(v)*100:+.0f}%, побед {sum(x>0 for x in v)}/{len(v)}, лучшая {max(v)*100:+.1f}%")
