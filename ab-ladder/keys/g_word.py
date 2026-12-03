import itertools, random, re
from fractions import Fraction as F
from g_common import *

def fmt_t(m): return f"{(m//60)%24:02d}:{m%60:02d}"

# ---------- T1: tank with phases ----------
def gen_tank(rng,tid):
    while True:
        a=rng.choice([3,4,5,6,8,10,12]); b=rng.choice([4,5,6,8,10,12,15]); c=rng.choice([6,8,9,10,12,15,20])
        s=rng.choice([F(0),F(1,4),F(1,5),F(1,3),F(1,10)])
        t1=rng.randint(1,3); t2=t1+rng.randint(1,3)
        # phases by hour boundaries: [0,t1): A ; [t1,t2): A+B ; [t2,inf): A+B-C
        rates=[F(1,a*60),F(1,a*60)+F(1,b*60),F(1,a*60)+F(1,b*60)-F(1,c*60)]
        if rates[2]<=0: continue
        # method 1: exact solve
        vol=s; t=F(0); bounds=[0,t1*60,t2*60]; res=None; bad=False
        for k in range(3):
            end=bounds[k+1] if k<2 else None
            need=(1-vol)/rates[k]
            if end is None or t+need<=end:
                res=t+need; break
            vol+=rates[k]*(end-t); t=F(end)
        if res.denominator!=1: continue
        # method 2: minute simulation
        vol=s; m=0; sim=None
        while m<2000:
            r=rates[0] if m<bounds[1] else rates[1] if m<bounds[2] else rates[2]
            vol+=r; m+=1
            if vol>=1: sim=(m,vol); break
        assert sim==(int(res),1)
        if int(res)<150: continue
        break
    sp=" Distractors"  # none
    p=(f"A rectangular water tank is 2.4 m tall and 3 m long. Its inlet pipe A is a 5 cm pipe that, on its own, would fill the empty tank in {a} hours, while the wider pipe B would fill the empty tank in {b} hours by itself. A drain at the bottom, if left open on a full tank, would empty it in {c} hours. "
       f"Water costs 0.4 cents per litre and the pump runs on a 230 V supply. At 08:00 the tank is exactly {s.numerator}/{s.denominator} full" + (" (i.e. empty)" if s==0 else "") + f"; pipe A is opened and runs continuously from then on. Pipe B is opened {t1} hour{'s' if t1>1 else ''} after pipe A. The drain is opened {t2} hours after pipe A (and stays open). Both pipes and the drain keep running until the tank is exactly full, flows are constant and add up. "
       f"Assume the tank is never empty before it becomes full.\n\nHow many minutes after 08:00 is the tank exactly full?\n\n"+foot('int'))
    p=p.replace("exactly 0/1 full (i.e. empty)","empty")
    return Task(tid,'word-problem',p,'int',str(int(res)),"exact piecewise solve vs minute-by-minute simulation")

# ---------- T2: ages ----------
def gen_ages(rng,tid):
    names=rng.sample(['Mara','Jonas','Petra','Iwo','Livia','Tomas','Greta','Anton'],3)
    while True:
        ages=[rng.randint(6,58) for _ in range(3)]
        clues=[]
        tries=0
        while len(clues)<3 and tries<200:
            tries+=1
            t=rng.choice(['sum','diff','mult','past','future','past','future'])
            p,q=rng.sample(range(3),2)
            if t=='sum': c=('sum',sum(ages))
            elif t=='diff':
                if ages[p]<=ages[q]: continue
                c=('diff',p,q,ages[p]-ages[q])
            elif t=='mult':
                if ages[p]%ages[q]: continue
                c=('mult',p,q,ages[p]//ages[q])
                if c[3]<2: continue
            else:
                y=rng.randint(2,12)
                sgn=-1 if t=='past' else 1
                ap,aq=ages[p]+sgn*y,ages[q]+sgn*y
                if aq<=0 or ap%aq or ap//aq<2: continue
                c=(t,p,q,ap//aq,y)
            if c not in clues: clues.append(c)
        if len(clues)<3: continue
        def ok(c,A):
            t=c[0]
            if t=='sum': return sum(A)==c[1]
            if t=='diff': return A[c[1]]-A[c[2]]==c[3]
            if t=='mult': return A[c[1]]==c[3]*A[c[2]]
            if t=='past': return A[c[1]]-c[4]==c[3]*(A[c[2]]-c[4]) and A[c[2]]-c[4]>0
            if t=='future': return A[c[1]]+c[4]==c[3]*(A[c[2]]+c[4])
        sols=[A for A in itertools.product(range(1,100),repeat=3) if all(ok(c,A) for c in clues)]
        if len(sols)!=1: continue
        # method 2: Gaussian elimination with Fractions
        rows=[]
        for c in clues:
            t=c[0]
            if t=='sum': rows.append([F(1),F(1),F(1),F(c[1])])
            else:
                r=[F(0)]*4; p,q,k=c[1],c[2],c[3]
                if t=='diff': r[p]=F(1); r[q]=F(-1); r[3]=F(k)
                elif t=='mult': r[p]=F(1); r[q]=F(-k); r[3]=F(0)
                elif t=='past': y=c[4]; r[p]=F(1); r[q]=F(-k); r[3]=F(y-k*y)
                else: y=c[4]; r[p]=F(1); r[q]=F(-k); r[3]=F(k*y-y)
                rows.append(r)
        M=[r[:] for r in rows]
        for i in range(3):
            piv=next(j for j in range(i,3) if M[j][i]!=0); M[i],M[piv]=M[piv],M[i]
            M[i]=[x/M[i][i] for x in M[i]]
            for j in range(3):
                if j!=i: M[j]=[x-M[j][i]*y for x,y in zip(M[j],M[i])]
        gs=tuple(int(M[i][3]) for i in range(3)); assert gs==sols[0]==tuple(ages)
        break
    def txt(c):
        N=names; t=c[0]
        if t=='sum': return f"The three of them are {c[1]} years old in total (adding their ages together)."
        if t=='diff': return f"{N[c[1]]} is {c[3]} years older than {N[c[2]]}."
        if t=='mult': return f"{N[c[1]]} is exactly {c[3]} times as old as {N[c[2]]}."
        if t=='past': return f"{c[4]} years ago, {N[c[1]]} was exactly {c[3]} times as old as {N[c[2]]} was then."
        if t=='future': return f"In {c[4]} years, {N[c[1]]} will be exactly {c[3]} times as old as {N[c[2]]} will be then."
    extra=[f"{names[0]} owns {rng.randint(2,9)} cats and is {rng.randint(150,190)} cm tall.",f"{names[1]} has lived in {rng.randint(2,6)} different cities and was born in {rng.choice(['March','June','October'])}.",f"{names[2]} has {rng.randint(2,5)} siblings and has run {rng.randint(3,40)} marathons."]
    who=rng.randrange(3); y=rng.randint(4,15)
    lines=[f"Three friends, {names[0]}, {names[1]} and {names[2]}, have whole-number ages (in years, today). Here is everything we know:",""]
    items=[txt(c) for c in clues]+extra; rng.shuffle(items)
    lines+=[f"- {t}" for t in items]
    lines+=["",f"How old will {names[who]} be in {y} years?","",foot('int')]
    return Task(tid,'word-problem',"\n".join(lines),'int',str(ages[who]+y),"brute-force over ages 1..99 (unique) vs Gaussian elimination")

# ---------- T3: shopping total ----------
def gen_shop(rng,tid):
    pool=[('notebook',False),('espresso beans',True),('desk lamp',False),('olive oil',True),('headphones',False),('pasta',True),('backpack',False),('chocolate',True)]
    while True:
        its=rng.sample(pool,5)
        rows=[]
        for nm,food in its:
            price=rng.choice(range(250,6000,25))  # cents
            q=rng.randint(1,7)
            rows.append([nm,food,price,q])
        b3=rng.choice(rows)           # buy 2 get 1 free item
        sale=rng.choice([10,20,25,30,40]); tax=rng.choice([5,8,10,20,25]); coupon=rng.choice([500,800,1000,1500]); thr=rng.choice([4000,6000,8000,10000]); ship=695; free_ship=rng.choice([5000,7500,10000])
        # method 1 (cents, Fractions)
        sub=F(0); taxable=F(0); lines=[]
        for nm,food,price,q in rows:
            unit=F(price) if food else F(price)*(100-sale)/100
            paid=q-(q//3 if rows.index(b3)==rows.index([nm,food,price,q]) else 0)
            amt=unit*paid; sub+=amt
            if not food: taxable+=amt
        taxamt=taxable*tax/100
        total=sub+taxamt-(coupon if sub>=thr else 0)+(0 if sub>=free_ship else ship)
        if total.denominator!=1 or taxamt.denominator!=1 or sub.denominator!=1: continue
        # method 2: integer arithmetic per line with scaled check
        S2=0;T2=0
        for nm,food,price,q in rows:
            free=(q//3) if nm==b3[0] else 0
            payq=q-free
            line=price*payq*(100 if food else 100-sale)
            assert line%100==0
            S2+=line//100
            if not food: T2+=line//100
        assert (T2*tax)%100==0
        tot2=S2+T2*tax//100-(coupon if S2>=thr else 0)+(0 if S2>=free_ship else ship)
        assert tot2==total
        if total<=0: continue
        break
    d=lambda c:f"${c//100}.{c%100:02d}"
    lst='\n'.join(f"- {nm} ({'food' if food else 'non-food'}): {d(price)} each, quantity {q}" for nm,food,price,q in rows)
    p=(f"Dana is checking out at an online store (the store was founded in 1998 and Dana has earned 340 loyalty points on this order, which are worth nothing at checkout). Her basket:\n\n{lst}\n\n"
       f"The store applies these rules in this order:\n"
       f"1. A {sale}% sale on every NON-food item (food items are not discounted). The sale applies to the unit price.\n"
       f"2. Buy-3-pay-2 on the {b3[0]}: for every complete group of 3 units of {b3[0]} in the basket, one unit is free (so quantity q pays for q - floor(q/3) units).\n"
       f"3. The 'subtotal' is the sum of the resulting line amounts.\n"
       f"4. Sales tax of {tax}% is charged on the discounted amounts of NON-food items only (food is tax-exempt).\n"
       f"5. Shipping is {d(ship)} unless the subtotal is at least {d(free_ship)}, in which case it is free.\n"
       f"6. A coupon of {d(coupon)} is subtracted from the final amount (after tax and shipping) only if the subtotal is at least {d(thr)}.\n\n"
       f"What is the final amount Dana pays, in dollars? Give it with exactly two decimals, e.g. 123.40 (no currency symbol).\n"
       f"All amounts above happen to come out in whole cents, so no rounding is needed.\n\nFinish your response with a final line of exactly the form:\nANSWER: <amount with two decimals>")
    return Task(tid,'word-problem',p,'num',f"{int(total)//100}.{int(total)%100:02d}","Fraction arithmetic vs scaled-integer arithmetic")

# ---------- T4: trains ----------
def gen_trains(rng,tid):
    while True:
        D=rng.choice(range(300,601,20))
        v1=rng.choice([60,90,120,150]); v2=rng.choice([60,90,120,150])
        T1=rng.randrange(6*60,8*60,5); delay1=rng.choice([0,6,9,12,15]); T2=T1+rng.randrange(-30,60,5); delay2=rng.choice([0,0,5,10])
        stops1=sorted([(rng.choice(range(40,D//2,10)),rng.choice([4,6,8,10,12])), (rng.choice(range(D//2,D-40,10)),rng.choice([4,6,8,10,12]))],key=lambda x:x[0])
        if stops1[0][0]==stops1[1][0]: continue
        stop2=(rng.choice(range(40,D-40,10)),rng.choice([5,8,10,15]))   # distance from Y
        # positions measured from X. function pos(t) in Fractions (km), t in minutes absolute
        def mk(start,v,stops,rev):
            bp=[(F(start),F(0))]  # (time,dist travelled)
            t=F(start); d=F(0); sp=F(v,60)
            for sd,sl in stops:
                t+=(sd-d)/sp; d=F(sd); bp.append((t,d)); t+=sl; bp.append((t,d))
            t+=(D-d)/sp; bp.append((t,F(D)))
            def pos(x):
                if x<=bp[0][0]: dd=F(0)
                elif x>=bp[-1][0]: dd=F(D)
                else:
                    for (t0,d0),(t1,d1) in zip(bp,bp[1:]):
                        if t0<=x<=t1:
                            dd=d0 if t1==t0 else d0+(d1-d0)*(x-t0)/(t1-t0); break
                return F(D)-dd if rev else dd
            return bp,pos
        s1=T1+delay1; s2=T2+delay2
        b1,p1=mk(s1,v1,stops1,False)
        b2,p2=mk(s2,v2,[(stop2[0],stop2[1])],True)
        # method 1: breakpoints grid, solve linear on each interval
        times=sorted({x for x,_ in b1}|{x for x,_ in b2}); meet=None
        for t0,t1 in zip(times,times[1:]):
            g0=p1(t0)-p2(t0); g1=p1(t1)-p2(t1)
            if g0<0<=g1 or g0==0:
                if g0==0: meet=t0
                else: meet=t0+(t1-t0)*(-g0)/(g1-g0)
                break
        if meet is None or meet.denominator!=1: continue
        # method 2: minute-stepping
        m=None
        for x in range(min(s1,s2)-5,min(s1,s2)+2000):
            if p1(F(x))>=p2(F(x)): m=x;break
        if m is None or F(m)!=meet and not (p1(F(m))>p2(F(m)) and False): 
            # allow exact equality case only
            continue
        assert p1(F(m))==p2(F(m)) and p1(F(m-1))<p2(F(m-1))
        break
    st=lambda lst: ' and '.join(f"{d} km from the start for {l} minutes" for d,l in lst)
    p=(f"Two trains share one straight single track between Xtown and Ytown, which are {D} km apart. Both trains travel at constant cruising speed between stops and ignore acceleration.\n\n"
       f"- Train 1 (12 carriages) is scheduled to leave Xtown for Ytown at {fmt_t(T1)}, but actually departs {delay1} minutes late. Its cruising speed is {v1} km/h. It stops at {st(stops1)} (distances measured from Xtown), then continues.\n"
       f"- Train 2 (8 carriages) is scheduled to leave Ytown for Xtown at {fmt_t(T2)}" + (f", but actually departs {delay2} minutes late" if delay2 else ", and leaves on time") + f". Its cruising speed is {v2} km/h. It stops once, at a station {stop2[0]} km from Ytown, for {stop2[1]} minutes, then continues.\n\n"
       f"The trains meet at the first moment when they are at the same point of the track (possibly inside a station). At what clock time do they meet? Give the answer as HH:MM (the meeting happens at a whole minute, on the same day).\n\nFinish your response with a final line of exactly the form:\nANSWER: HH:MM")
    return Task(tid,'word-problem',p,'str',fmt_t(int(meet)),"piecewise-linear exact solve vs minute-by-minute stepping")

# ---------- T5: ledger chain ----------
def gen_ledger(rng,tid,nsteps=12,njars=5):
    J="ABCDEF"[:njars]
    while True:
        cnt={j:rng.randint(6,40) for j in J}
        init=dict(cnt); ops=[]; ok=True
        for _ in range(nsteps):
            for tries in range(200):
                t=rng.choice(['frac','double','pool','fixed','frac','fixed','lose'])
                x,y=rng.sample(J,2)
                if t=='frac':
                    fr=rng.choice([(1,2),(1,3),(2,3),(1,4),(3,4),(1,5),(2,5)])
                    if cnt[x]*fr[0]%fr[1] or cnt[x]==0: continue
                    k=cnt[x]*fr[0]//fr[1]; cnt[x]-=k; cnt[y]+=k; ops.append(('frac',x,y,fr)); break
                if t=='double':   # y gives x as many as x has
                    if cnt[y]<cnt[x] or cnt[x]==0: continue
                    k=cnt[x]; cnt[x]+=k; cnt[y]-=k; ops.append(('double',x,y)); break
                if t=='pool':
                    if (cnt[x]+cnt[y])%2: continue
                    s=(cnt[x]+cnt[y])//2; cnt[x]=cnt[y]=s; ops.append(('pool',x,y)); break
                if t=='fixed':
                    k=rng.randint(2,12)
                    if cnt[x]<k: continue
                    cnt[x]-=k; cnt[y]+=k; ops.append(('fixed',x,y,k)); break
                if t=='lose':
                    pc=rng.choice([(1,2),(1,3),(1,4)])
                    if cnt[x]*pc[0]%pc[1] or cnt[x]==0: continue
                    k=cnt[x]*pc[0]//pc[1]; cnt[x]-=k; ops.append(('lose',x,None,pc)); break
            else: ok=False;break
        if ok: break
    def otext(o):
        t,x,y=o[0],o[1],o[2]
        if t=='frac': return f"Jar {x} gives {o[3][0]}/{o[3][1]} of the marbles it currently holds to jar {y}."
        if t=='double': return f"Jar {y} gives jar {x} exactly as many marbles as jar {x} holds at that moment (so jar {x}'s count doubles)."
        if t=='pool': return f"Jars {x} and {y} pour all their marbles together and then split them into two equal halves, one half back into each jar."
        if t=='fixed': return f"Jar {x} gives {o[3]} marbles to jar {y}."
        if t=='lose': return f"{o[3][0]}/{o[3][1]} of the marbles in jar {x} roll away and are lost forever."
    texts=[otext(o) for o in ops]
    # method 2: parse back and execute
    c2=dict(init)
    for tx in texts:
        m=re.match(r"^Jar (\w) gives (\d+)/(\d+) of the marbles it currently holds to jar (\w)\.$",tx)
        if m: x,a,b,y=m.group(1),int(m.group(2)),int(m.group(3)),m.group(4); k=c2[x]*a//b; c2[x]-=k;c2[y]+=k; continue
        m=re.match(r"^Jar (\w) gives jar (\w) exactly as many marbles as jar \w holds at that moment",tx)
        if m: y,x=m.group(1),m.group(2); k=c2[x]; c2[y]-=k; c2[x]+=k; continue
        m=re.match(r"^Jars (\w) and (\w) pour all",tx)
        if m: x,y=m.group(1),m.group(2); s=(c2[x]+c2[y])//2; c2[x]=c2[y]=s; continue
        m=re.match(r"^Jar (\w) gives (\d+) marbles to jar (\w)\.$",tx)
        if m: x,k,y=m.group(1),int(m.group(2)),m.group(3); c2[x]-=k;c2[y]+=k; continue
        m=re.match(r"^(\d+)/(\d+) of the marbles in jar (\w) roll away",tx)
        if m: a,b,x=int(m.group(1)),int(m.group(2)),m.group(3); c2[x]-=c2[x]*a//b; continue
        raise ValueError(tx)
    assert c2==cnt
    q=rng.choice(J); q2=rng.choice([j for j in J if j!=q])
    ans=cnt[q]-cnt[q2]
    colours=['red','blue','green','amber']
    p=(f"A child keeps marbles in {njars} jars labelled {', '.join(J)}. Initially: "+', '.join(f"jar {j} holds {init[j]}" for j in J)+f". (The child also owns a separate drawer with {rng.randint(20,90)} pencils and a bag with {rng.randint(10,60)} buttons, which play no role below. The marbles come in {len(colours)} colours, but colours are irrelevant.) "
       f"Then the following {len(texts)} things happen, strictly in this order:\n\n"+'\n'.join(f"{i+1}. {t}" for i,t in enumerate(texts))+
       f"\n\nAll counts stay whole numbers throughout. At the end, how many more marbles does jar {q} hold than jar {q2}? (If jar {q} holds fewer, give a negative number.)\n\n"
       f"Finish your response with a final line of exactly the form:\nANSWER: <integer>")
    return Task(tid,'word-problem-chain',p,'int',str(ans),"direct simulation vs parse-back-of-text + re-execution")
