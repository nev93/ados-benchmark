import random, itertools, re
from g_common import *

CATS = {
 'Nationality': ['Brit','Dane','German','Norwegian','Swede','Pole'],
 'Colour': ['red','green','white','yellow','blue','black'],
 'Pet': ['dog','cat','horse','fish','bird','rabbit'],
 'Drink': ['tea','coffee','milk','beer','water','juice'],
 'Hobby': ['painting','chess','knitting','rowing','darts','baking'],
}
ORDER = ['Nationality','Colour','Pet','Drink','Hobby']

def CAP(s): return s[0].upper()+s[1:]
def it_txt(it): return f"the house with {it[0]} = {it[1]}"

def clue_text(cl):
    t=cl[0]
    if t=='same':   return f"{CAP(it_txt(cl[1]))} is the house with {cl[2][0]} = {cl[2][1]}."
    if t=='notsame':return f"{CAP(it_txt(cl[1]))} is NOT the house with {cl[2][0]} = {cl[2][1]}."
    if t=='left':   return f"{CAP(it_txt(cl[1]))} is immediately to the left of {it_txt(cl[2])}."
    if t=='adj':    return f"{CAP(it_txt(cl[1]))} and {it_txt(cl[2])} are next to each other."
    if t=='before': return f"{CAP(it_txt(cl[1]))} is somewhere to the left of {it_txt(cl[2])} (not necessarily adjacent)."
    if t=='at':     return f"{CAP(it_txt(cl[1]))} is house number {cl[2]}."
    if t=='notat':  return f"{CAP(it_txt(cl[1]))} is NOT house number {cl[2]}."
    if t=='between':return f"{CAP(it_txt(cl[1]))} is strictly between {it_txt(cl[2])} and {it_txt(cl[3])} (in either order, not necessarily adjacent to them)."
    if t=='either': return f"{CAP(it_txt(cl[1]))} is either house number {cl[2]} or house number {cl[3]}."
    raise ValueError(t)

def clue_items(cl):
    return [x for x in cl[1:] if isinstance(x,tuple)]

def ev_pos(cl,P):
    t=cl[0]; a=P[cl[1]]
    if t=='same': return a==P[cl[2]]
    if t=='notsame': return a!=P[cl[2]]
    if t=='left': return a+1==P[cl[2]]
    if t=='adj': return abs(a-P[cl[2]])==1
    if t=='before': return a<P[cl[2]]
    if t=='at': return a==cl[2]
    if t=='notat': return a!=cl[2]
    if t=='between': return min(P[cl[2]],P[cl[3]])<a<max(P[cl[2]],P[cl[3]])
    if t=='either': return a in (cl[2],cl[3])

def rand_clue(rng, sol, n, cats, types):
    t=rng.choice(types)
    def rit():
        c=rng.choice(cats); return (c, rng.choice(list(sol[c].keys())))
    for _ in range(100):
        a=rit()
        if t in ('at','notat','either'):
            pa=sol[a[0]][a[1]]
            if t=='at': cl=('at',a,pa)
            elif t=='notat':
                cl=('notat',a,rng.choice([p for p in range(1,n+1) if p!=pa]))
            else:
                o=rng.choice([p for p in range(1,n+1) if p!=pa]); cl=('either',a,min(pa,o),max(pa,o))
            return cl
        b=rit()
        if a==b or a[0]==b[0] and t in('same',): continue
        pa,pb=sol[a[0]][a[1]],sol[b[0]][b[1]]
        if t=='same' and pa==pb and a[0]!=b[0]: return ('same',a,b)
        if t=='notsame' and pa!=pb and a[0]!=b[0]: return ('notsame',a,b)
        if t=='left' and pa+1==pb: return ('left',a,b)
        if t=='adj' and abs(pa-pb)==1: return ('adj',a,b)
        if t=='before' and pa<pb: return ('before',a,b)
        if t=='between':
            c=rit()
            if len({a,b,c})==3 and min(pb,sol[c[0]][c[1]])<pa<max(pb,sol[c[0]][c[1]]): return ('between',a,b,c)
    return None

# ---------- solver 1: MRV forward-checking over items ----------
def solve1(n, vals, clues, limit=2):
    cats=list(vals)
    items=[(c,v) for c in cats for v in vals[c]]
    cl_of={it:[] for it in items}
    for cl in clues:
        for it in set(clue_items(cl)): cl_of[it].append(cl)
    sols=[]
    P={}; used={c:set() for c in cats}
    def dom(var):
        r=[]
        for p in range(1,n+1):
            if p in used[var[0]]: continue
            P[var]=p; ok=True
            for cl in cl_of[var]:
                if all(i in P for i in clue_items(cl)) and not ev_pos(cl,P): ok=False;break
            del P[var]
            if ok: r.append(p)
        return r
    def rec():
        if len(sols)>=limit: return
        un=[i for i in items if i not in P]
        if not un: sols.append(dict(P)); return
        best=None;bd=None
        for v in un:
            d=dom(v)
            if not d: return
            if best is None or len(d)<len(bd): best,bd=v,d
            if len(d)==1: break
        for p in bd:
            P[best]=p; used[best[0]].add(p)
            rec()
            del P[best]; used[best[0]].discard(p)
            if len(sols)>=limit: return
    rec()
    return sols

# ---------- solver 2: category-wise permutations over a grid ----------
def solve2(n, vals, clues, limit=2):
    cats=list(vals)
    # order categories by clue involvement
    cnt={c:0 for c in cats}
    for cl in clues:
        for it in clue_items(cl): cnt[it[0]]+=1
    cats.sort(key=lambda c:-cnt[c])
    clue_at={}
    for cl in clues:
        last=max(cats.index(it[0]) for it in clue_items(cl))
        clue_at.setdefault(last,[]).append(cl)
    grid=[dict() for _ in range(n)]   # grid[pos-1][cat]=val
    def where(it):
        for i,h in enumerate(grid):
            if h.get(it[0])==it[1]: return i+1
    def ok(cl):
        t=cl[0]; a=where(cl[1])
        if t in('same','notsame','left','adj','before'):
            b=where(cl[2])
            return {'same':a==b,'notsame':a!=b,'left':b-a==1,'adj':abs(a-b)==1,'before':a<b}[t]
        if t=='at': return a==cl[2]
        if t=='notat': return a!=cl[2]
        if t=='either': return a==cl[2] or a==cl[3]
        if t=='between':
            b=where(cl[2]);c=where(cl[3]); return (b<a<c) or (c<a<b)
    sols=[]
    def rec(k):
        if len(sols)>=limit: return
        if k==len(cats):
            sols.append({(c,grid[i][c]):i+1 for i in range(n) for c in cats}); return
        c=cats[k]
        for perm in itertools.permutations(vals[c]):
            for i in range(n): grid[i][c]=perm[i]
            if all(ok(cl) for cl in clue_at.get(k,[])): rec(k+1)
            if len(sols)>=limit: break
        for i in range(n): grid[i].pop(c,None)
    rec(0)
    return sols

# ---------- parse text back to clues (independent check of rendering) ----------
ITEM=r"the house with (\w+) = (\w+)"
def parse_clue(s):
    def I(m,k): return (m.group(2*k-1),m.group(2*k))
    pats=[
     ('same',  rf"^The house with (\w+) = (\w+) is the house with (\w+) = (\w+)\.$"),
     ('notsame',rf"^The house with (\w+) = (\w+) is NOT the house with (\w+) = (\w+)\.$"),
     ('left',  rf"^The house with (\w+) = (\w+) is immediately to the left of the house with (\w+) = (\w+)\.$"),
     ('adj',   rf"^The house with (\w+) = (\w+) and the house with (\w+) = (\w+) are next to each other\.$"),
     ('before',rf"^The house with (\w+) = (\w+) is somewhere to the left of the house with (\w+) = (\w+) \(not necessarily adjacent\)\.$"),
    ]
    for t,p in pats:
        m=re.match(p,s)
        if m: return (t,I(m,1),I(m,2))
    m=re.match(r"^The house with (\w+) = (\w+) is house number (\d+)\.$",s)
    if m: return ('at',(m.group(1),m.group(2)),int(m.group(3)))
    m=re.match(r"^The house with (\w+) = (\w+) is NOT house number (\d+)\.$",s)
    if m: return ('notat',(m.group(1),m.group(2)),int(m.group(3)))
    m=re.match(r"^The house with (\w+) = (\w+) is either house number (\d+) or house number (\d+)\.$",s)
    if m: return ('either',(m.group(1),m.group(2)),int(m.group(3)),int(m.group(4)))
    m=re.match(r"^The house with (\w+) = (\w+) is strictly between the house with (\w+) = (\w+) and the house with (\w+) = (\w+) \(in either order, not necessarily adjacent to them\)\.$",s)
    if m: return ('between',I(m,1),I(m,2),I(m,3))
    raise ValueError(s)

TYPES_BY_LEVEL = {
 1: ['same','same','left','adj','at'],
 2: ['same','left','adj','before','notsame','at'],
 3: ['same','left','adj','before','notsame','notat','either','between'],
}

def gen_zebra(rng, tid, n, ncat, level, verify_perm=True):
    cats=ORDER[:ncat]
    vals={}
    for c in cats:
        v=rng.sample(CATS[c],n); vals[c]=v
    sol={}
    for c in cats:
        perm=list(range(1,n+1)); rng.shuffle(perm)
        sol[c]={v:perm[i] for i,v in enumerate(vals[c])}
    types=TYPES_BY_LEVEL[level]
    clues=[]
    while True:
        cl=rand_clue(rng,sol,n,cats,types)
        if cl is None or cl in clues: continue
        clues.append(cl)
        if len(clues)>=n+2 and len(solve1(n,vals,clues,2))==1: break
    # prune redundant clues
    order=list(range(len(clues))); rng.shuffle(order)
    keep=set(order)
    for i in order:
        trial=[clues[j] for j in keep if j!=i]
        if len(solve1(n,vals,trial,2))==1: keep.discard(i)
    clues=[clues[j] for j in sorted(keep)]
    rng.shuffle(clues)
    S=solve1(n,vals,clues,2); assert len(S)==1
    P=S[0]
    # question
    qc,tc=rng.sample(cats,2)
    qv=rng.choice(vals[tc])
    ans=[v for v in vals[qc] if P[(qc,v)]==P[(tc,qv)]][0]
    lines=[f"{n} houses stand in a row, numbered 1 (leftmost) to {n} (rightmost). Each house has exactly one value from each category below, and no two houses share a value within a category.",""]
    for c in cats: lines.append(f"- {c}: {', '.join(vals[c])}")
    lines+=["","Clues:"]
    texts=[clue_text(cl) for cl in clues]
    lines+= [f"{i+1}. {t}" for i,t in enumerate(texts)]
    lines+=["",f"Question: what is the {qc} value of {it_txt((tc,qv))}?","",foot('str',f"{qc} value, exactly as written in the list above")]
    # verification: parse text back, solve with solver 2 (perm-based)
    parsed=[parse_clue(t) for t in texts]
    assert parsed==[tuple(c) for c in clues], "render/parse mismatch"
    if verify_perm:
        S2=solve2(n,vals,parsed,2); assert len(S2)==1 and S2[0]==P
    assert len(S2)==1 if verify_perm else True
    return Task(tid,'logic-grid',"\n".join(lines),'str',ans,"MRV-CSP solver (unique) vs text-parse-back + category-permutation solver",{'n':n,'cats':ncat,'clues':len(clues)})

# ---------------- knights & liars ----------------
NAMES=['Ava','Ben','Cy','Dee','Eli','Fay','Gus','Hal','Ivy']
def kk_text(st,names):
    t=st[0]
    N=lambda j:names[j]
    if t=='is':   return f'"{N(st[1])} is a {"knight" if st[2] else "liar"}."'
    if t=='same': return f'"{N(st[1])} and {N(st[2])} are the same type."'
    if t=='diff': return f'"{N(st[1])} and {N(st[2])} are different types."'
    if t=='count':return f'"Exactly {st[1]} of the {len(names)} of us are knights."'
    if t=='atleast':return f'"At least {st[1]} of the {len(names)} of us are knights."'
    if t=='and':  return f'"{N(st[1])} is a {"knight" if st[3] else "liar"} and {N(st[2])} is a {"knight" if st[4] else "liar"}."'
    if t=='or':   return f'"Either {N(st[1])} is a {"knight" if st[3] else "liar"} or {N(st[2])} is a {"knight" if st[4] else "liar"} (or both)."'
    if t=='xor':  return f'"Exactly one of these is true: {N(st[1])} is a {"knight" if st[3] else "liar"}; {N(st[2])} is a {"knight" if st[4] else "liar"}."'
def kk_eval(st,K):
    t=st[0]
    if t=='is': return K[st[1]]==st[2]
    if t=='same': return K[st[1]]==K[st[2]]
    if t=='diff': return K[st[1]]!=K[st[2]]
    if t=='count': return sum(K)==st[1]
    if t=='atleast': return sum(K)>=st[1]
    a=(K[st[1]]==st[3]); b=(K[st[2]]==st[4])
    if t=='and': return a and b
    if t=='or': return a or b
    if t=='xor': return a!=b
def kk_parse(line,names):
    s=line.strip().split(': ',1)[1]; sp=s.split(' says ',1)
    spk=names.index(s.split(' says ')[0]); txt=s.split(' says ',1)[1].strip('"')
    idx={nm:i for i,nm in enumerate(names)}
    ty=lambda w:w=='knight'
    m=re.match(r"^(\w+) is a (knight|liar)\.$",txt)
    if m: return spk,('is',idx[m.group(1)],ty(m.group(2)))
    m=re.match(r"^(\w+) and (\w+) are the same type\.$",txt)
    if m: return spk,('same',idx[m.group(1)],idx[m.group(2)])
    m=re.match(r"^(\w+) and (\w+) are different types\.$",txt)
    if m: return spk,('diff',idx[m.group(1)],idx[m.group(2)])
    m=re.match(r"^Exactly (\d+) of the \d+ of us are knights\.$",txt)
    if m: return spk,('count',int(m.group(1)))
    m=re.match(r"^At least (\d+) of the \d+ of us are knights\.$",txt)
    if m: return spk,('atleast',int(m.group(1)))
    m=re.match(r"^(\w+) is a (knight|liar) and (\w+) is a (knight|liar)\.$",txt)
    if m: return spk,('and',idx[m.group(1)],idx[m.group(3)],ty(m.group(2)),ty(m.group(4)))
    m=re.match(r"^Either (\w+) is a (knight|liar) or (\w+) is a (knight|liar) \(or both\)\.$",txt)
    if m: return spk,('or',idx[m.group(1)],idx[m.group(3)],ty(m.group(2)),ty(m.group(4)))
    m=re.match(r"^Exactly one of these is true: (\w+) is a (knight|liar); (\w+) is a (knight|liar)\.$",txt)
    if m: return spk,('xor',idx[m.group(1)],idx[m.group(3)],ty(m.group(2)),ty(m.group(4)))
    raise ValueError(txt)

def kk_solutions(n,sts):
    out=[]
    for K in itertools.product([True,False],repeat=n):
        if all(kk_eval(sts[i],K)==K[i] for i in range(n)): out.append(K)
    return out

def gen_kk(rng,tid,n):
    names=NAMES[:n]
    while True:
        sts=[]
        for i in range(n):
            t=rng.choice(['is','same','diff','count','atleast','and','or','xor','and','or','xor'])
            j,k=rng.sample([x for x in range(n) if x!=i] if t in('is','same','diff','and','or','xor') and rng.random()<.8 else range(n),2)
            if t=='is': sts.append(('is',j,rng.random()<.5))
            elif t in('same','diff'): sts.append((t,j,k))
            elif t=='count': sts.append(('count',rng.randint(2,n-2)))
            elif t=='atleast': sts.append(('atleast',rng.randint(2,n-1)))
            else: sts.append((t,j,k,rng.random()<.5,rng.random()<.5))
        S=kk_solutions(n,sts)
        if len(S)==1 and 2<=sum(S[0])<=n-2: break
    lines=[f"On an island, every inhabitant is either a knight (always tells the truth) or a liar (always lies). {n} islanders, {', '.join(names)}, each make exactly one statement:",""]
    texts=[]
    for i in range(n):
        texts.append(f"{names[i]} says {kk_text(sts[i],names)}")
    lines+= [f"{i+1}: {t}" for i,t in enumerate(texts)]
    lines+=["","Determine who is a knight and who is a liar. A statement 'Exactly k of ...' counts the speaker too.","",
            f"Give the answer as a string of {n} letters, one per islander in the order listed above, using K for knight and L for liar.",foot('str',f"{n}-letter string of K/L")]
    K=S[0]; ans=''.join('K' if x else 'L' for x in K)
    # verify by parse-back + independent propagation-free enumeration over *liar sets* using knights-first ordering
    sts2=[]
    for i,t in enumerate(texts):
        spk,st=kk_parse(f"{i+1}: {t}",names); assert spk==i; sts2.append(st)
    assert sts2==sts
    sols=[]
    for r in range(n+1):
        for kn in itertools.combinations(range(n),r):
            Ks=[i in kn for i in range(n)]
            good=True
            for i in range(n):
                v=kk_eval(sts2[i],Ks)
                if Ks[i] and not v: good=False;break
                if (not Ks[i]) and v: good=False;break
            if good: sols.append(''.join('K' if x else 'L' for x in Ks))
    assert sols==[ans]
    return Task(tid,'knights-liars',"\n".join(lines),'str',ans,"enumeration over assignments vs parse-back + knight-subset enumeration")
