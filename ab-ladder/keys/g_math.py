import itertools, random, math
from functools import lru_cache
from math import comb, gcd
from fractions import Fraction
from g_common import *

def lcm(*a):
    r=1
    for x in a: r=r*x//gcd(r,x)
    return r

# ---- T1: inclusion-exclusion ----
def gen_ie(rng,tid):
  while True:
    a,b,c=rng.sample([4,6,9,10,12,14,15,18,21,22,25,26,28,33,35],3)
    d=rng.choice([2,3,5,7,11,13])
    N=rng.randint(3000,9999)
    if sum(1 for n in range(1,N+1) if sum(n%x==0 for x in (a,b,c))>=2 and n%d)>=150: break
  if True:
    # count n in [1,N] divisible by at least two of a,b,c, and NOT divisible by d
    def cnt(M,mod_extra=1):  # numbers <=M divisible by >=2 of a,b,c and by mod_extra
        f=lambda *x: M//lcm(*x,mod_extra)
        return f(a,b)+f(a,c)+f(b,c)-2*f(a,b,c)
    ans=cnt(N)-cnt(N,d)
    chk=sum(1 for n in range(1,N+1) if sum(n%x==0 for x in (a,b,c))>=2 and n%d!=0)
    assert ans==chk
    p=(f"How many integers n with 1 <= n <= {N} are divisible by at least two of the three numbers {a}, {b} and {c}, and are NOT divisible by {d}?\n\n"+foot('int'))
    return Task(tid,'combinatorics',p,'int',str(ans),"inclusion-exclusion formula vs brute-force loop")

# ---- T1: arrangements with no equal neighbours ----
def gen_letters(rng,tid,length,pattern):
    letters=rng.sample("ABCDEFGHJKLMNPRSTUWXYZ",len(pattern))
    word=[]
    for l,c in zip(letters,pattern): word+= [l]*c
    assert len(word)==length
    cnts=tuple(pattern)
    @lru_cache(None)
    def f(cs,last):
        if sum(cs)==0: return 1
        t=0
        for i,x in enumerate(cs):
            if x and i!=last:
                l=list(cs); l[i]-=1; t+=f(tuple(l),i)
        return t
    ans=f(cnts,-1)
    chk=sum(1 for p in set(itertools.permutations(word)) if all(p[i]!=p[i+1] for i in range(len(p)-1)))
    assert ans==chk
    w=''.join(rng.sample(word,len(word)))
    p=(f"Consider all distinct rearrangements of the letters of the multiset {{{', '.join(sorted(word))}}} (that is, strings of length {length} using exactly these letters; strings that differ only by swapping identical letters count once). How many of these strings have no two identical letters next to each other?\n\n"+foot('int'))
    return Task(tid,'combinatorics',p,'int',str(ans),"memoised DP vs brute-force enumeration of distinct permutations")

# ---- T2: lattice paths with blocked cells and run-length rule ----
def gen_lattice(rng,tid,R,C,nblocked,maxrun):
    while True:
        blocked=set()
        while len(blocked)<nblocked:
            x,y=rng.randint(0,C),rng.randint(0,R)
            if (x,y) not in((0,0),(C,R)): blocked.add((x,y))
        # DP over (x,y,lastdir,runlen)
        @lru_cache(None)
        def f(x,y,d,r):
            if (x,y) in blocked: return 0
            if (x,y)==(C,R): return 1
            t=0
            for nd,(dx,dy) in enumerate([(1,0),(0,1)]):
                nr=r+1 if nd==d else 1
                if nr>maxrun: continue
                nx,ny=x+dx,y+dy
                if nx<=C and ny<=R: t+=f(nx,ny,nd,nr)
            return t
        ans=f(0,0,-1,0)
        if 40<=ans<=400: break
    # brute: enumerate all monotone paths as strings
    cnt=0
    for ups in itertools.combinations(range(R+C),R):
        s=['R']*(R+C)
        for u in ups: s[u]='U'
        x=y=0; ok=True; run=0; last=None
        for ch in s:
            if ch==last: run+=1
            else: run=1; last=ch
            if run>maxrun: ok=False;break
            if ch=='R': x+=1
            else: y+=1
            if (x,y) in blocked: ok=False;break
        cnt+=ok
    assert cnt==ans
    bl=', '.join(f"({x},{y})" for x,y in sorted(blocked))
    p=(f"A token starts at (0,0) on a grid and must reach ({C},{R}). Each move is either one step Right (x increases by 1) or one step Up (y increases by 1). "
       f"The cells {bl} are blocked and may not be visited. In addition, the token may never make more than {maxrun} consecutive moves in the same direction (so, e.g., {'R'*(maxrun+1)} is forbidden anywhere in the move sequence).\n\nHow many different move sequences take the token from (0,0) to ({C},{R})?\n\n"+foot('int'))
    return Task(tid,'combinatorics',p,'int',str(ans),"DP over (cell,run) vs brute-force enumeration of all monotone paths")

# ---- T3: digit counting ----
def gen_digits(rng,tid):
    N=rng.randint(40000,99999)
    forb=set(rng.sample(range(10),2)); S=rng.randint(17,26)
    def ok(n):
        ds=[int(c) for c in str(n)]
        return sum(ds)==S and not (set(ds)&forb)
    # digit DP
    digs=[int(c) for c in str(N)]; L=len(digs)
    allowed=[d for d in range(10) if d not in forb]
    @lru_cache(None)
    def g(pos,s,tight,started):
        if pos==L: return 1 if (started and s==S) else 0
        t=0
        for d in range(0,(digs[pos] if tight else 9)+1):
            if d==0 and not started:
                t+=g(pos+1,s,tight and d==digs[pos],False)
            elif d in forb: continue
            else:
                if s+d>S: continue
                t+=g(pos+1,s+d,tight and d==digs[pos],True)
        return t
    ans=g(0,0,True,False)
    chk=sum(1 for n in range(1,N+1) if ok(n))
    assert ans==chk
    fl=' or '.join(str(x) for x in sorted(forb))
    p=(f"How many positive integers n with n <= {N} have decimal digits that add up to exactly {S} and contain neither the digit {sorted(forb)[0]} nor the digit {sorted(forb)[1]} anywhere in their decimal representation?\n\n"+foot('int'))
    return Task(tid,'combinatorics',p,'int',str(ans),"digit DP vs brute-force loop")

# ---- T3: bounded compositions ----
def gen_comp(rng,tid):
    k=5
    while True:
        lo=[rng.randint(0,3) for _ in range(k)]
        hi=[l+rng.randint(3,9) for l in lo]
        n=rng.randint(sum(lo)+8,sum(hi)-6)
        # IE
        sh=n-sum(lo); u=[h-l for h,l in zip(hi,lo)]
        ie=0
        for r in range(k+1):
            for S in itertools.combinations(range(k),r):
                m=sh-sum(u[i]+1 for i in S)
                if m>=0: ie+=(-1)**r*comb(m+k-1,k-1)
        if 300<=ie<=20000: break
    # DP
    dp={0:1}
    for i in range(k):
        nd={}
        for s,c in dp.items():
            for x in range(lo[i],hi[i]+1): nd[s+x]=nd.get(s+x,0)+c
        dp=nd
    br=sum(1 for xs in itertools.product(*[range(l,h+1) for l,h in zip(lo,hi)]) if sum(xs)==n)
    assert ie==dp.get(n,0)==br
    cons='\n'.join(f"- {l} <= x{i+1} <= {h}" for i,(l,h) in enumerate(zip(lo,hi)))
    p=(f"How many ordered 5-tuples of integers (x1, x2, x3, x4, x5) satisfy x1 + x2 + x3 + x4 + x5 = {n} together with all of the following bounds?\n\n{cons}\n\n"+foot('int'))
    return Task(tid,'combinatorics',p,'int',str(ie),"inclusion-exclusion vs DP vs brute-force enumeration")

# ---- T4: sum over a long iterated map (cycle) ----
def gen_cycle(rng,tid):
    while True:
        m=rng.randint(60,200); c=rng.randint(1,m-1); x0=rng.randint(0,m-1)
        seen={}; x=x0; i=0; seq=[]
        while x not in seen:
            seen[x]=i; seq.append(x); x=(x*x+c)%m; i+=1
        mu=seen[x]; lam=i-mu
        if 7<=lam<=16 and 3<=mu<=12: break
    N=rng.randint(10**11,10**12)
    # sum of x_1..x_N where x_0=x0, x_{i+1}=x_i^2+c mod m
    def term(i):  # x_i
        return seq[i] if i<len(seq) else seq[mu+(i-mu)%lam]
    # method 1: tail + cycles
    # terms indexed 1..N
    full=N-0
    tail=[seq[i] for i in range(1,mu)] if mu>1 else []
    # x_1..x_{mu-1} tail; x_mu.. cycle
    n_rest=N-len(tail)
    q,r=divmod(n_rest,lam)
    cyc=seq[mu:mu+lam]
    ans1=sum(tail)+q*sum(cyc)+sum(cyc[:r])
    # method 2: binary lifting on (map,sum)
    f={x:(x*x+c)%m for x in range(m)}
    nxt=[f[x] for x in range(m)]; sm=[f[x] for x in range(m)]  # sum of next 1 term
    tot=0; cur=x0; n=N
    pw_n,pw_s=nxt,sm
    while n:
        if n&1:
            tot+=pw_s[cur]; cur=pw_n[cur]
        n>>=1
        pw_s=[pw_s[x]+pw_s[pw_n[x]] for x in range(m)]
        pw_n=[pw_n[pw_n[x]] for x in range(m)]
    assert tot==ans1
    p=(f"Define a sequence by x_0 = {x0} and x_(k+1) = (x_k^2 + {c}) mod {m} for k >= 0 (so every term is an integer from 0 to {m-1}). Compute the exact value of the sum x_1 + x_2 + ... + x_N for N = {N:,}.\n\n"+foot('int'))
    return Task(tid,'number-theory',p.replace(f"{N:,}",str(N)),'int',str(ans1),"cycle decomposition vs binary lifting on (map,sum)")

# ---- T4: permutations avoiding forbidden cells ----
def gen_forb(rng,tid,n,nf):
    while True:
        cells=set()
        while len(cells)<nf: cells.add((rng.randrange(n),rng.randrange(n)))
        @lru_cache(None)
        def f(i,mask):
            if i==n: return 1
            return sum(f(i+1,mask|1<<j) for j in range(n) if not mask>>j&1 and (i,j) not in cells)
        ans=f(0,0)
        if 60<=ans<=int(math.factorial(n)*0.25): break
    br=sum(1 for p in itertools.permutations(range(n)) if all((i,p[i]) not in cells for i in range(n)))
    assert br==ans
    people="ABCDEFGH"[:n]; jobs=[str(i+1) for i in range(n)]
    forb={}
    for (i,j) in sorted(cells): forb.setdefault(people[i],[]).append(j+1)
    lst='\n'.join(f"- {p} cannot do job {', '.join(map(str,v))}" for p,v in sorted(forb.items()))
    p=(f"{n} workers ({', '.join(people)}) are each assigned to exactly one of {n} jobs (numbered 1 to {n}), with every job done by exactly one worker. Restrictions:\n\n{lst}\n\n(Anyone not listed has no restrictions.) How many valid assignments are there?\n\n"+foot('int'))
    return Task(tid,'combinatorics',p,'int',str(ans),"bitmask DP vs brute-force over all permutations")
