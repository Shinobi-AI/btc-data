# МОНТЕ-КАРЛО ФАВОРИТА (14.12.2026, по аудиту Дементьева: «не рассыплется ли портфель при другом порядке убытков»).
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
