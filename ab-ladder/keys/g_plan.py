import itertools, random, re, heapq
from functools import lru_cache
from g_common import *

# ================= makespan scheduling =================
def sched_A(n,m,dur,preds):
    """enumerate all topological orders, list-schedule each (start = max(pred finish, earliest free machine))"""
    best=[10**9]
    fin=[0]*n
    def rec(placed,order_mask,free):
        if len(placed)==n:
            best[0]=min(best[0],max(fin)); return
        for i in range(n):
            if order_mask>>i&1: continue
            if all(order_mask>>p&1 for p in preds[i]):
                rt=max([fin[p] for p in preds[i]],default=0)
                k=min(range(m),key=lambda j:free[j])
                s=max(rt,free[k]); old=free[k]; free[k]=s+dur[i]; fin[i]=s+dur[i]
                if max(fin[j] for j in placed+[i])<best[0]:
                    rec(placed+[i],order_mask|1<<i,free)
                free[k]=old
    rec([],0,[0]*m)
    return best[0]

def sched_B(n,m,dur,preds):
    full=(1<<n)-1
    @lru_cache(None)
    def f(done,running):
        if done==full and not running: return 0
        started=done
        for _,i in running: started|=1<<i
        ready=[i for i in range(n) if not started>>i&1 and all(done>>p&1 for p in preds[i])]
        free=m-len(running); best=10**9
        for k in range(0,min(free,len(ready))+1):
            for S in itertools.combinations(ready,k):
                newrun=running+tuple((dur[i],i) for i in S)
                if not newrun: continue
                t=min(r for r,_ in newrun)
                nd=done; nr=[]
                for r,i in newrun:
                    if r==t: nd|=1<<i
                    else: nr.append((r-t,i))
                best=min(best,t+f(nd,tuple(sorted(nr))))
        return best
    return f(0,())

def greedy(n,m,dur,preds,key):
    done=set(); fin={}; t=0; running=[]; started=set()
    while len(done)<n:
        ready=[i for i in range(n) if i not in started and all(p in done for p in preds[i])]
        ready.sort(key=key)
        while ready and len(running)<m:
            i=ready.pop(0); started.add(i); running.append((t+dur[i],i))
        t=min(r for r,_ in running)
        for r,i in [x for x in running if x[0]==t]: done.add(i)
        running=[x for x in running if x[0]!=t]
    return t

def gen_make(rng,tid,n,m,maxd,pp=0.3):
    names=[chr(65+i) for i in range(n)]
    while True:
        dur=[rng.randint(1,maxd) for _ in range(n)]
        preds=[[] for _ in range(n)]
        for i in range(1,n):
            for j in range(i):
                if rng.random()<pp and len(preds[i])<2: preds[i].append(j)
        # levels for critical-path greedy
        succ=[[j for j in range(n) if i in preds[j]] for i in range(n)]
        lvl=[0]*n
        for i in reversed(range(n)): lvl[i]=dur[i]+max([lvl[j] for j in succ[i]],default=0)
        a=sched_A(n,m,dur,preds)
        lb=max(max(lvl),-(-sum(dur)//m))
        g1=greedy(n,m,dur,preds,lambda i:(-lvl[i],i)); g2=greedy(n,m,dur,preds,lambda i:(-dur[i],i)); g3=greedy(n,m,dur,preds,lambda i:i)
        if a>lb and g1>a and g2>a: break
    b=sched_B(n,m,dur,preds)
    assert a==b,(a,b)
    perm=list(range(n)); rng.shuffle(perm)
    rows='\n'.join(f"- Task {names[i]}: takes {dur[i]} hours; requires {', '.join(names[p] for p in preds[i]) if preds[i] else 'nothing'} to be finished first" for i in perm)
    p=(f"A workshop has {m} identical machines/workers and {n} tasks. Each task takes the stated whole number of hours, runs without interruption on a single worker, and a worker can do only one task at a time. A task can start only once ALL of its prerequisites have been completely finished (a task may start at the same instant its last prerequisite finishes). Workers may be left idle on purpose if that helps. All work starts at time 0.\n\n{rows}\n\n"
       f"What is the minimum possible time (in hours) at which all {n} tasks are finished?\n\n"+foot('int'))
    return Task(tid,'scheduling',p,'int',str(a),"enumeration of all topological orders with list scheduling vs exact event-state search (idling allowed)",{'greedy_cp':g1,'greedy_lpt':g2,'lb':lb})

# ================= time-dependent route =================
def hhmm(t): return f"{t//60:02d}:{t%60:02d}"
CITIES=['Alder','Brook','Cinder','Dunmore','Elm','Fenwick','Garrow','Hale']
def route_dij(nodes,edges,src,dst,t0,buf):
    best={src:t0}; pq=[(t0,src)]
    while pq:
        t,u=heapq.heappop(pq)
        if t>best.get(u,10**9): continue
        if u==dst: return t
        for (a,b,deps,dur) in edges:
            if a!=u: continue
            ready=t if u==src else t+buf
            c=[d for d in deps if d>=ready]
            if not c: continue
            arr=min(c)+dur
            if arr<best.get(b,10**9): best[b]=arr; heapq.heappush(pq,(arr,b))
    return None
def route_dfs(nodes,edges,src,dst,t0,buf):
    best=[None]
    def rec(u,t,vis):
        if u==dst:
            if best[0] is None or t<best[0]: best[0]=t
            return
        for (a,b,deps,dur) in edges:
            if a!=u or b in vis: continue
            ready=t if u==src else t+buf
            c=[d for d in deps if d>=ready]
            if c: rec(b,min(c)+dur,vis|{b})
    rec(src,t0,{src})
    return best[0]
def gen_route(rng,tid,nn,ne,buf,t0range=(7*60,9*60)):
    nodes=CITIES[:nn]
    while True:
        edges=[]; seen=set()
        # ensure a chain exists
        while len(edges)<ne:
            a,b=rng.sample(nodes,2)
            if (a,b) in seen: continue
            seen.add((a,b))
            dur=rng.choice(range(25,141,5)); k=rng.randint(2,4)
            first=rng.randint(6*60,10*60)
            deps=sorted(first+rng.randrange(0,5)*rng.choice([30,45,60,75]) for _ in range(k)); deps=sorted(set(deps))
            edges.append((a,b,deps,dur))
        src,dst=rng.sample(nodes,2); t0=rng.randrange(t0range[0],t0range[1],5)
        r1=route_dij(nodes,edges,src,dst,t0,buf)
        if r1 is None: continue
        # require direct edge not optimal and >=2 transfers path optimal
        direct=[e for e in edges if e[0]==src and e[1]==dst]
        r2=route_dfs(nodes,edges,src,dst,t0,buf)
        assert r1==r2
        # count hops of optimal: re-run dfs w/ restriction: require best uses >=3 legs: check best with <=2 legs is worse
        def best_legs(maxlegs):
            best=[None]
            def rec(u,t,vis,l):
                if u==dst:
                    if best[0] is None or t<best[0]: best[0]=t
                    return
                if l==maxlegs: return
                for (a,b,deps,dur) in edges:
                    if a!=u or b in vis: continue
                    ready=t if u==src else t+buf
                    c=[d for d in deps if d>=ready]
                    if c: rec(b,min(c)+dur,vis|{b},l+1)
            rec(src,t0,{src},0); return best[0]
        b2=best_legs(2)
        if b2 is None or b2>r1:
            break
    lines=[]
    for (a,b,deps,dur) in sorted(edges):
        lines.append(f"- {a} -> {b}: departures at {', '.join(hhmm(d) for d in deps)}; journey takes {dur} minutes")
    p=(f"A small rail network has the following one-way services (all times are on the same day, 24-hour clock). Each listed service runs exactly at the stated departure times.\n\n"+'\n'.join(lines)+
       f"\n\nRules: you can only travel along these services in the stated direction. When changing trains at an intermediate station you need at least {buf} minutes between arriving and the next departure (at your starting station there is no such requirement: you can board any train departing at or after your start time). Waiting at stations is allowed.\n\n"
       f"You are at {src} at {hhmm(t0)}. What is the earliest possible time you can arrive at {dst}?\n\nGive the answer as HH:MM (24-hour clock).\nFinish your response with a final line of exactly the form:\nANSWER: HH:MM")
    return Task(tid,'planning-route',p,'str',hhmm(r1),"Dijkstra (earliest arrival) vs exhaustive simple-path search; checked that <=2-leg routes are not optimal")

# ================= timetable counting =================
def ctext(c):
    t=c[0]
    if t=='before': return f"Talk {c[1]} must be earlier than talk {c[2]}."
    if t=='notslot': return f"Talk {c[1]} cannot be in slot {c[2]}."
    if t=='apart': return f"Talks {c[1]} and {c[2]} must be at least {c[3]} slots apart."
    if t=='adj': return f"Talks {c[1]} and {c[2]} must be in consecutive slots (in either order)."
    if t=='notadj': return f"Talks {c[1]} and {c[2]} must NOT be in consecutive slots."
    if t=='end': return f"Talk {c[1]} must be either the first slot or the last slot."
def cparse(s):
    for t,p in [('before',r"^Talk (\w) must be earlier than talk (\w)\.$"),('notslot',r"^Talk (\w) cannot be in slot (\d+)\.$"),
                ('apart',r"^Talks (\w) and (\w) must be at least (\d+) slots apart\.$"),('adj',r"^Talks (\w) and (\w) must be in consecutive slots \(in either order\)\.$"),
                ('notadj',r"^Talks (\w) and (\w) must NOT be in consecutive slots\.$"),('end',r"^Talk (\w) must be either the first slot or the last slot\.$")]:
        m=re.match(p,s)
        if m:
            g=list(m.groups()); return tuple([t]+[int(x) if x.isdigit() else x for x in g])
    raise ValueError(s)
def check(c,pos):
    t=c[0]
    if t=='before': return pos[c[1]]<pos[c[2]]
    if t=='notslot': return pos[c[1]]!=c[2]
    if t=='apart': return abs(pos[c[1]]-pos[c[2]])>=c[3]
    if t=='adj': return abs(pos[c[1]]-pos[c[2]])==1
    if t=='notadj': return abs(pos[c[1]]-pos[c[2]])!=1
    if t=='end': return pos[c[1]] in (1,len(pos))
def count1(n,cons):
    L="ABCDEFGH"[:n]; cnt=0
    for p in itertools.permutations(range(1,n+1)):
        pos=dict(zip(L,p))
        if all(check(c,pos) for c in cons): cnt+=1
    return cnt
def check2(c,pos,n):
    # independent formulation: via sorted order of letters by slot
    order=sorted(pos,key=lambda x:pos[x]); t=c[0]
    ix=lambda x: order.index(x)
    if t=='before': return ix(c[1])<ix(c[2]) if len(pos)==n else pos[c[1]]<pos[c[2]]
    if t=='notslot': return not(pos[c[1]]==c[2])
    if t=='apart': return not(abs(pos[c[1]]-pos[c[2]])<c[3])
    if t=='adj': return pos[c[1]]-pos[c[2]] in (1,-1)
    if t=='notadj': return pos[c[1]]-pos[c[2]] not in (1,-1)
    if t=='end': return pos[c[1]]==1 or pos[c[1]]==n
def count2(n,cons):
    L="ABCDEFGH"[:n]
    by_last={}
    for c in cons:
        letters=[x for x in c[1:] if isinstance(x,str)]
        by_last.setdefault(max(L.index(x) for x in letters),[]).append(c)
    cnt=0; pos={}
    def rec(k,used):
        nonlocal cnt
        if k==n: cnt+=1; return
        for s in range(1,n+1):
            if s in used: continue
            pos[L[k]]=s
            # constraints involving only first k+1 letters, evaluated with n known
            ok=True
            for c in by_last.get(k,[]):
                if not check2(c,{**pos},n): ok=False;break
            if ok: rec(k+1,used|{s})
            del pos[L[k]]
    rec(0,frozenset()); return cnt
def gen_count(rng,tid,n,lo,hi):
    L="ABCDEFGH"[:n]
    hidden=list(range(1,n+1)); rng.shuffle(hidden); hp=dict(zip(L,hidden))
    cons=[]
    types=['before','before','notslot','apart','adj','notadj','end','notslot']
    while True:
        t=rng.choice(types)
        x,y=rng.sample(L,2)
        if t in('apart','adj','notadj'): x,y=sorted((x,y))
        c={'before':('before',x,y),'notslot':('notslot',x,rng.randint(1,n)),'apart':('apart',x,y,rng.randint(2,3)),
           'adj':('adj',x,y),'notadj':('notadj',x,y),'end':('end',x)}[t]
        if not check(c,hp) or c in cons: continue
        cons.append(c)
        k=count1(n,cons)
        if k<=hi and len(cons)>=n: break
    if k<lo: return gen_count(rng,tid,n,lo,hi)
    texts=[ctext(c) for c in cons]
    parsed=[cparse(t) for t in texts]; assert parsed==cons
    k2=count2(n,parsed); assert k2==k
    p=(f"A conference has {n} talks, named {', '.join(L)}, to be given one per slot in {n} consecutive slots numbered 1 to {n} (each talk in exactly one slot, each slot used exactly once). The schedule must satisfy ALL of these rules:\n\n"+'\n'.join(f"{i+1}. {t}" for i,t in enumerate(texts))+
       f"\n\nHow many different valid schedules (assignments of talks to slots) are there?\n\n"+foot('int'))
    return Task(tid,'scheduling-count',p,'int',str(k),"brute force over all permutations vs parse-back + incremental backtracking")
