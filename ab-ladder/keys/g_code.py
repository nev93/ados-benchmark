import itertools, random, re, json, signal, heapq, copy
from collections import deque
from fractions import Fraction as F
from g_common import *

# ====================== bug-finding via line mutation ======================
BASES={}
BASES['b1']=dict(
 spec="solve(a, K) returns the number of NON-EMPTY contiguous subarrays of the integer list a whose elements sum to exactly K. Inputs: a has length 0..30 with integer elements (possibly negative or zero); K is an integer.",
 src='''def solve(a, K):
    seen = {0: 1}
    prefix = 0
    count = 0
    for x in a:
        prefix += x
        count += seen.get(prefix - K, 0)
        seen[prefix] = seen.get(prefix, 0) + 1
    return count''')
BASES['b2']=dict(
 spec="solve(intervals) takes a list of closed integer intervals [s, e] (s <= e; the list may be empty, unsorted, and contain duplicates and nested intervals; 0..25 intervals, endpoints in -20..40). Two intervals are in the same group if they can be chained together by intervals that share at least one point (so [1,3] and [3,5] touch and belong to the same group, while [1,3] and [4,5] do not). It returns the number of groups.",
 src='''def solve(intervals):
    if not intervals:
        return 0
    iv = sorted(intervals)
    groups = 1
    cur_end = iv[0][1]
    for s, e in iv[1:]:
        if s > cur_end:
            groups += 1
            cur_end = e
        else:
            cur_end = max(cur_end, e)
    return groups''')
BASES['b3']=dict(
 spec="solve(a, k, S) returns the length of the longest contiguous subarray of a that contains AT MOST k distinct values and has an element sum of AT MOST S (return 0 if no non-empty subarray qualifies). Inputs: a is a list of 0..30 non-negative integers (each 0..9), 1 <= k <= 5, 0 <= S <= 60.",
 src='''def solve(a, k, S):
    counts = {}
    distinct = 0
    total = 0
    best = 0
    left = 0
    for right, x in enumerate(a):
        if counts.get(x, 0) == 0:
            distinct += 1
        counts[x] = counts.get(x, 0) + 1
        total += x
        while distinct > k or total > S:
            y = a[left]
            counts[y] -= 1
            if counts[y] == 0:
                distinct -= 1
            total -= y
            left += 1
        best = max(best, right - left + 1)
    return best''')
BASES['b4']=dict(
 spec="solve(s, t) returns the 'optimal string alignment' distance between strings s and t: the minimum number of operations to turn s into t, where an operation is inserting one character, deleting one character, substituting one character, or swapping two ADJACENT characters, each costing 1, with the restriction that no substring may be edited more than once (so e.g. solve('ca','abc') is 3, not 2). Inputs: strings over the alphabet {a,b,c} of length 0..9.",
 src='''def solve(s, t):
    n, m = len(s), len(t)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if s[i - 1] == t[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and s[i - 1] == t[j - 2] and s[i - 2] == t[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[n][m]''')
BASES['b5']=dict(
 spec="solve(n, edges, src, dst): an undirected weighted graph has vertices 0..n-1 (1 <= n <= 8) and edges given as a list of [u, v, w] with integer weights 1 <= w <= 20 (possibly parallel edges; no self-loops). A route from src to dst may use ONE edge (at most one, anywhere on the route, chosen freely) at half price, where the half price of weight w is w // 2 (integer division). solve returns the minimum possible total cost of a route from src to dst, or -1 if dst is unreachable.",
 src='''import heapq

def solve(n, edges, src, dst):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    INF = float('inf')
    dist = [[INF, INF] for _ in range(n)]
    dist[src][0] = 0
    pq = [(0, src, 0)]
    while pq:
        d, u, used = heapq.heappop(pq)
        if d > dist[u][used]:
            continue
        for v, w in adj[u]:
            if d + w < dist[v][used]:
                dist[v][used] = d + w
                heapq.heappush(pq, (d + w, v, used))
            if used == 0 and d + w // 2 < dist[v][1]:
                dist[v][1] = d + w // 2
                heapq.heappush(pq, (d + w // 2, v, 1))
    best = min(dist[dst])
    return best if best != INF else -1''')

def brute_b1(a,K):
    return sum(1 for i in range(len(a)) for j in range(i+1,len(a)+1) if sum(a[i:j])==K)
def brute_b2(iv):
    n=len(iv); par=list(range(n))
    def find(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for i in range(n):
        for j in range(i):
            if max(iv[i][0],iv[j][0])<=min(iv[i][1],iv[j][1]): par[find(i)]=find(j)
    return len({find(i) for i in range(n)})
def brute_b3(a,k,S):
    best=0
    for i in range(len(a)):
        for j in range(i+1,len(a)+1):
            w=a[i:j]
            if len(set(w))<=k and sum(w)<=S: best=max(best,j-i)
    return best
def brute_b4(s,t):
    from functools import lru_cache
    @lru_cache(None)
    def f(i,j):   # distance between suffixes
        if i==len(s): return len(t)-j
        if j==len(t): return len(s)-i
        c=min(1+f(i+1,j),1+f(i,j+1),(0 if s[i]==t[j] else 1)+f(i+1,j+1))
        if i+1<len(s) and j+1<len(t) and s[i]==t[j+1] and s[i+1]==t[j]:
            c=min(c,1+f(i+2,j+2))
        return c
    return f(0,0)
def brute_b5(n,edges,src,dst):
    INF=10**9
    D=[[INF]*n for _ in range(n)]
    for i in range(n): D[i][i]=0
    for u,v,w in edges:
        D[u][v]=min(D[u][v],w); D[v][u]=min(D[v][u],w)
    for k in range(n):
        for i in range(n):
            for j in range(n): D[i][j]=min(D[i][j],D[i][k]+D[k][j])
    best=D[src][dst]
    for u,v,w in edges:
        for a,b in ((u,v),(v,u)):
            best=min(best,D[src][a]+w//2+D[b][dst])
    return -1 if best>=INF else best
BRUTE={'b1':brute_b1,'b2':brute_b2,'b3':brute_b3,'b4':brute_b4,'b5':brute_b5}

def tests_b1(r,N):
    T=[]
    for _ in range(N):
        L=r.choice([0,1,2,3,5,8,12,20,30]); lo,hi=r.choice([(-3,3),(-2,4),(0,3),(-5,5),(-1,1)])
        a=[r.randint(lo,hi) for _ in range(L)]; K=r.choice([0,0,1,2,3,-1,5,r.randint(-4,8)])
        T.append([a,K])
    return T
def tests_b2(r,N):
    T=[]
    for _ in range(N):
        L=r.choice([0,1,2,3,5,8,12,20,25]); span=r.choice([6,12,30,60])
        iv=[]
        for _ in range(L):
            s=r.randint(-20,40-1); e=min(40,s+r.choice([0,0,1,2,3,5,10,span]))
            iv.append([s,e])
        T.append([iv])
    return T
def tests_b3(r,N):
    T=[]
    for _ in range(N):
        L=r.choice([0,1,2,4,6,10,15,30]); mx=r.choice([2,4,9])
        a=[r.randint(0,mx) for _ in range(L)]
        T.append([a,r.randint(1,5),r.choice([0,1,3,6,10,20,40,60,r.randint(0,60)])])
    return T
def tests_b4(r,N):
    T=[]
    for _ in range(N):
        n=r.randint(0,9); m=r.randint(0,9)
        al=r.choice(['ab','abc','abc','ac'])
        s=''.join(r.choice(al) for _ in range(n))
        if r.random()<.5:
            t=list(s)
            for _ in range(r.randint(0,3)):
                if len(t)>1 and r.random()<.6:
                    i=r.randrange(len(t)-1); t[i],t[i+1]=t[i+1],t[i]
                elif t and r.random()<.5: t[r.randrange(len(t))]=r.choice('abc')
                else: t.insert(r.randint(0,len(t)),r.choice('abc'))
            t=''.join(t)[:9]
        else: t=''.join(r.choice(al) for _ in range(m))
        T.append([s,t])
    return T
def tests_b5(r,N):
    T=[]
    for _ in range(N):
        n=r.randint(1,8); ne=r.randint(0,12) if n>1 else 0
        ed=[]
        for _ in range(ne):
            u,v=r.sample(range(n),2); ed.append([u,v,r.choice([1,2,3,5,7,10,15,20,r.randint(1,20)])])
        T.append([n,ed,r.randrange(n),r.randrange(n)])
    return T
TESTS={'b1':tests_b1,'b2':tests_b2,'b3':tests_b3,'b4':tests_b4,'b5':tests_b5}

class TO(Exception): pass
def _alarm(sig,frm): raise TO()
def run_func(src,args_list,tmo=0.3):
    g={}
    out=[]
    try: exec(compile(src,'<m>','exec'),g)
    except Exception: return None
    fn=g['solve']
    signal.signal(signal.SIGALRM,_alarm)
    for a in args_list:
        signal.setitimer(signal.ITIMER_REAL,tmo)
        try: out.append(('ok',fn(*copy.deepcopy(a))))
        except TO: out.append(('to',None)); signal.setitimer(signal.ITIMER_REAL,0); break
        except Exception: out.append(('err',None))
        finally: signal.setitimer(signal.ITIMER_REAL,0)
    return out

MUT=[(r'<=','<'),(r'>=','>'),(r'(?<![<>=!+\-])<(?!=)','<='),(r'(?<![<>=!+\-])>(?!=)','>='),(r'==','!='),(r'!=','=='),
     (r'\+=','-='),(r'-=','+='),(r'(?<![+\-=<>!])\+(?![=+])','-'),(r'(?<![+\-=<>!\(,\[ ])-(?![=\-])','+'),
     (r'\bmin\b','max'),(r'\bmax\b','min'),(r'\band\b','or'),(r'\bor\b','and'),
     (r'\b0\b','1'),(r'\b1\b','0'),(r'\b1\b','2'),(r'\b2\b','1'),(r'\b2\b','3'),(r'\b2\b','0')]
def mutants(src):
    lines=src.split('\n'); res=[]
    for li,ln in enumerate(lines):
        if ln.startswith('import') or ln.startswith('def ') or not ln.strip(): continue
        for pat,rep in MUT:
            for m in re.finditer(pat,ln):
                new=ln[:m.start()]+rep+ln[m.end():]
                if new==ln: continue
                ml=lines[:]; ml[li]=new
                s='\n'.join(ml)
                try: compile(s,'<m>','exec')
                except Exception: continue
                res.append((li+1,new,s))
    # dedupe
    seen=set(); out=[]
    for li,new,s in res:
        if s in seen: continue
        seen.add(s); out.append((li,new,s))
    return out

def expected_for(base,args_list):
    src=BASES[base]['src']
    out=run_func(src,args_list,tmo=2.0)
    exp=[]
    for (st,v),a in zip(out,args_list):
        assert st=='ok'
        assert v==BRUTE[base](*copy.deepcopy(a)),(base,a,v)
        exp.append(v)
    return exp

BAND={'b1':(0.25,0.95),'b2':(0.15,0.6),'b3':(0.03,0.25),'b4':(0.02,0.15),'b5':(0.01,0.3)}
def gen_bug(rng,tid,base,codedir):
    sel_tests=TESTS[base](random.Random(rng.random()),300)
    exp=expected_for(base,sel_tests)
    lo,hi=BAND[base]
    cands=[]
    for li,new,s in mutants(BASES[base]['src']):
        out=run_func(s,sel_tests)
        if out is None or len(out)<len(sel_tests): continue   # timeout
        kills=sum(1 for (st,v),e in zip(out,exp) if st!='ok' or v!=e)
        errs=sum(1 for st,_ in out if st=='err')
        k=kills/len(sel_tests)
        if lo<=k<=hi and errs/len(sel_tests)<0.02: cands.append((li,new,s,k))
    assert cands,(base,'no mutants in band')
    li,new,s,k=rng.choice(cands)
    # hidden tests: fresh seed, bigger set
    hidden=TESTS[base](random.Random(rng.random()),500)
    hexp=expected_for(base,hidden)
    out=run_func(s,hidden)
    assert any(st!='ok' or v!=e for (st,v),e in zip(out,hexp)), "mutant passes hidden tests"
    orig_line=BASES[base]['src'].split('\n')[li-1]
    fixed_ok=run_func(BASES[base]['src'],hidden,tmo=2.0)
    assert all(v==e for (st,v),e in zip(fixed_ok,hexp))
    numbered='\n'.join(f"{i+1:>2}  {l}" for i,l in enumerate(s.split('\n')))
    p=(f"The following Python function is supposed to behave as follows.\n\nSPECIFICATION: {BASES[base]['spec']}\n\n"
       f"```python\n{numbered}\n```\n\n"
       f"Exactly one line of this code is wrong (the line numbers on the left are not part of the code). Your fix will be checked automatically on a fixed set of several hundred sample inputs (not shown) that respect the stated input constraints: after replacing the one faulty line by your replacement, the function must return the correct result on every one of them. "
       f"Do not change the number of lines, and do not touch any other line. Keep the original indentation: write only the replacement code without leading spaces; the indentation of the original line will be re-applied automatically. The replacement must be a single line.\n\n"
       f"Finish your response with a final line of exactly the form:\nANSWER: <line number> | <replacement line>\n"
       f"For example: ANSWER: 7 | total += x * 2")
    key=dict(kind='code',base=base,source=s,tests=hidden,expected=hexp,reference_line=li,reference_text=orig_line.strip(),kill_rate=k)
    fn=f"{codedir}/{tid.replace('/','_')}.json"
    json.dump(key,open(fn,'w'))
    return Task(tid,'bug-fix',p,'code',f"{li} | {orig_line.strip()}","hidden tests: original program == independent brute force on 500 inputs; mutant fails; original line passes",{'file':fn,'base':base,'kill_rate':round(k,3),'n_candidates':len(cands)})

# ====================== long-horizon: register machine ======================
def gen_machine(rng,tid,iters,body_len):
    regs=['A','B','C']
    while True:
        init={'A':rng.randint(1,9),'B':rng.randint(1,9),'C':rng.randint(1,9),'D':iters}
        M=rng.choice([37,41,53,59,61,67])
        prog=[]
        # body
        body=[]
        for _ in range(body_len):
            t=rng.choice(['ADDK','ADD','MULK','SUB','ADD','MULK','ADDK'])
            x,y=rng.sample(regs,2)
            if t=='ADDK': body.append(('ADDK',x,rng.randint(1,9)))
            elif t=='MULK': body.append(('MULK',x,rng.randint(2,5)))
            else: body.append((t,x,y))
            if rng.random()<.5: body.append(('MOD',x,M))
        # conditional skip: insert JEVEN r, +2 before a random op
        pos=rng.randrange(1,len(body)-1)
        body.insert(pos,('JEVEN',rng.choice(regs),None))   # jump to pos+2 (skip next op)
        body.append(('MOD','A',M)); body.append(('MOD','B',M)); body.append(('MOD','C',M))
        prog=body+[('DEC','D'),('JNZ','D',1)]
        # fix JEVEN target (1-indexed lines): jump over the next op
        for i,ins in enumerate(prog):
            if ins[0]=='JEVEN': prog[i]=('JEVEN',ins[1],i+3)
        prog=[('ADDK','A',rng.randint(1,5))]+prog
        prog=[(ins if ins[0] not in('JEVEN','JNZ') else (ins[0],ins[1],ins[2]+1)) for ins in prog]   # shift targets for prologue
        # method 1
        def run1(prog):
            R=dict(init); pc=0; steps=0
            while pc<len(prog):
                ins=prog[pc]; op=ins[0]; steps+=1; pc+=1
                if op=='ADDK': R[ins[1]]+=ins[2]
                elif op=='MULK': R[ins[1]]*=ins[2]
                elif op=='ADD': R[ins[1]]+=R[ins[2]]
                elif op=='SUB': R[ins[1]]-=R[ins[2]]
                elif op=='MOD': R[ins[1]]%=ins[2]
                elif op=='DEC': R[ins[1]]-=1
                elif op=='JNZ':
                    if R[ins[1]]!=0: pc=ins[2]-1
                elif op=='JEVEN':
                    if R[ins[1]]%2==0: pc=ins[2]-1
                if steps>5000: return None
            return R,steps
        r=run1(prog)
        if r is None: continue
        R,steps=r
        if steps<60 or steps>200: continue
        break
    def itxt(ins):
        op=ins[0]
        if op=='ADDK': return f"ADD {ins[1]} {ins[2]}"
        if op=='MULK': return f"MUL {ins[1]} {ins[2]}"
        if op=='ADD': return f"ADDR {ins[1]} {ins[2]}"
        if op=='SUB': return f"SUBR {ins[1]} {ins[2]}"
        if op=='MOD': return f"MOD {ins[1]} {ins[2]}"
        if op=='DEC': return f"DEC {ins[1]}"
        if op=='JNZ': return f"JNZ {ins[1]} {ins[2]}"
        if op=='JEVEN': return f"JEVEN {ins[1]} {ins[2]}"
    lines=[f"{i+1}: {itxt(ins)}" for i,ins in enumerate(prog)]
    # method 2: parse text and execute with a different interpreter structure (dispatch table)
    P=[l.split(': ')[1].split() for l in lines]
    regs2=dict(init); pc=1; n=0
    ops={'ADD':lambda x,k:regs2.__setitem__(x,regs2[x]+int(k)),'MUL':lambda x,k:regs2.__setitem__(x,regs2[x]*int(k)),
         'ADDR':lambda x,y:regs2.__setitem__(x,regs2[x]+regs2[y]),'SUBR':lambda x,y:regs2.__setitem__(x,regs2[x]-regs2[y]),
         'MOD':lambda x,k:regs2.__setitem__(x,regs2[x]%int(k)),'DEC':lambda x:regs2.__setitem__(x,regs2[x]-1)}
    while 1<=pc<=len(P):
        ins=P[pc-1]; n+=1
        if ins[0]=='JNZ': pc=int(ins[2]) if regs2[ins[1]]!=0 else pc+1
        elif ins[0]=='JEVEN': pc=int(ins[2]) if regs2[ins[1]]%2==0 else pc+1
        else: ops[ins[0]](*ins[1:]); pc+=1
    assert regs2==R and n==steps
    ans=f"{R['A']},{R['B']},{R['C']},{R['D']}"
    p=(f"A tiny computer has four integer registers A, B, C, D. Before the program runs: A={init['A']}, B={init['B']}, C={init['C']}, D={init['D']}. The program is executed one instruction at a time starting at line 1, and stops when execution moves past the last line. The instructions are:\n\n"
       "- ADD X k: X = X + k (k is a constant)\n- MUL X k: X = X * k (k is a constant)\n- ADDR X Y: X = X + Y (Y is a register)\n- SUBR X Y: X = X - Y (Y is a register; X may become negative)\n"
       "- MOD X k: X = X mod k, always giving a result in 0..k-1 (also for negative X)\n- DEC X: X = X - 1\n- JNZ X L: if X is not 0, the next instruction executed is line L; otherwise continue with the next line\n- JEVEN X L: if X is even (0 counts as even; negative numbers use the usual parity), the next instruction executed is line L; otherwise continue with the next line\n\n"
       "Program:\n\n"+'\n'.join(lines)+"\n\nWhat are the final values of A, B, C and D? Give them as four integers separated by commas, in that order, with no spaces.\n\nFinish your response with a final line of exactly the form:\nANSWER: A,B,C,D")
    return Task(tid,'long-horizon-trace',p,'str',ans,"structured interpreter vs text-parse-back + dispatch-table interpreter",{'steps':steps})

# ====================== grid with keys and doors ======================
def gen_grid(rng,tid,R,C,dens,nk,MINGAP=6,MINLEN=30):
    assert nk<=4
    KEYS=''.join(chr(97+i) for i in range(nk)); DOORS=KEYS.upper()
    while True:
        g=[['#' if rng.random()<dens else '.' for _ in range(C)] for _ in range(R)]
        cells=[(r,c) for r in range(R) for c in range(C)]
        pts=rng.sample(cells,2+2*nk)
        S,E=pts[0],pts[1]
        for (r,c) in pts: g[r][c]='.'
        g[S[0]][S[1]]='S'; g[E[0]][E[1]]='E'
        keys=pts[2:2+nk]; doors=pts[2+nk:]
        for i,(r,c) in enumerate(keys): g[r][c]=chr(97+i)
        for i,(r,c) in enumerate(doors): g[r][c]=chr(65+i)
        grid=[''.join(row) for row in g]
        def bfs(open_doors):
            from collections import deque
            start=(S[0],S[1],0); dist={start:0}; q=deque([start])
            while q:
                r,c,m=q.popleft(); d=dist[(r,c,m)]
                if (r,c)==E: return d
                for dr,dc in((1,0),(-1,0),(0,1),(0,-1)):
                    nr,nc=r+dr,c+dc
                    if not(0<=nr<R and 0<=nc<C): continue
                    ch=grid[nr][nc]
                    if ch=='#': continue
                    nm=m
                    if ch in KEYS: nm|=1<<(ord(ch)-97)
                    if ch in DOORS and not open_doors and not (m>>(ord(ch)-65))&1: continue
                    s=(nr,nc,nm)
                    if s not in dist: dist[s]=d+1; q.append(s)
            return None
        a=bfs(False)
        if a is None: continue
        b=bfs(True)
        if a-b<MINGAP or a<MINLEN or a>80: continue
        # method 2: A* with manhattan heuristic
        def astar():
            h=lambda r,c:abs(r-E[0])+abs(c-E[1])
            pq=[(h(*S),0,S[0],S[1],0)]; best={(S[0],S[1],0):0}
            while pq:
                f,g_,r,c,m=heapq.heappop(pq)
                if (r,c)==E: return g_
                if best.get((r,c,m),10**9)<g_: continue
                for dr,dc in((1,0),(-1,0),(0,1),(0,-1)):
                    nr,nc=r+dr,c+dc
                    if not(0<=nr<R and 0<=nc<C) or grid[nr][nc]=='#': continue
                    nm=m; ch=grid[nr][nc]
                    if ch in KEYS: nm=m|(1<<('abcdef'.index(ch)))
                    if ch in DOORS and not (m>>('ABCDEF'.index(ch)))&1: continue
                    ng=g_+1
                    if ng<best.get((nr,nc,nm),10**9):
                        best[(nr,nc,nm)]=ng; heapq.heappush(pq,(ng+h(nr,nc),ng,nr,nc,nm))
            return None
        assert astar()==a
        break
    ks=', '.join(f"'{chr(97+i)}'" for i in range(nk)); ds=', '.join(f"'{chr(65+i)}'" for i in range(nk))
    p=("A robot moves on this grid ('#' = wall, '.' = empty floor, 'S' = start, 'E' = exit). Rows are listed top to bottom.\n\n"+'\n'.join(grid)+
       f"\n\nEach move takes the robot one cell up, down, left or right (no diagonals) onto a non-wall cell. Lowercase letters ({ks}) are keys: the robot picks a key up automatically the first time it steps onto that cell and keeps it forever. Uppercase letters ({ds}) are doors: door 'A' can only be entered if the robot already holds key 'a', door 'B' needs key 'b', and so on; a door cell that has been unlocked stays passable. Keys and doors do not take extra moves.\n\n"
       "What is the minimum number of moves for the robot to get from S to E? (A move onto a cell counts even if the cell is a key, a door or E.)\n\n"+foot('int'))
    return Task(tid,'long-horizon-planning',p,'int',str(a),"BFS over (cell,keys) vs A* with Manhattan heuristic",{'nodoor_dist':b})

# ====================== jug pouring ======================
def gen_jugs(rng,tid,caps_pool,min_moves):
    while True:
        caps=rng.choice(caps_pool); caps=list(caps); rng.shuffle(caps)
        total=max(caps)+rng.randint(0,0)
        start=[0]*len(caps); big=caps.index(max(caps)); start[big]=caps[big]
        n=len(caps)
        def nbrs(s):
            for i in range(n):
                if s[i]==0: continue
                for j in range(n):
                    if i==j or s[j]==caps[j]: continue
                    k=min(s[i],caps[j]-s[j]); t=list(s); t[i]-=k; t[j]+=k; yield tuple(t)
        from collections import deque
        dist={tuple(start):0}; q=deque([tuple(start)])
        while q:
            s=q.popleft()
            for t in nbrs(s):
                if t not in dist: dist[t]=dist[s]+1; q.append(t)
        # target: a jug (not the big one) must contain exactly t, choose target requiring many moves
        best={}
        for s,d in dist.items():
            for i in range(n):
                if i!=big and s[i]>0:
                    key=(i,s[i]); best[key]=min(best.get(key,10**9),d)
        cand=[(k,d) for k,d in best.items() if d>=min_moves]
        if not cand: continue
        (j,tv),d1=rng.choice(cand)
        # method 2: Bellman-Ford on explicitly enumerated state graph
        import itertools as it
        states=[s for s in it.product(*[range(c+1) for c in caps]) if sum(s)==total]
        INF=10**9; D={s:INF for s in states}; D[tuple(start)]=0
        changed=True
        while changed:
            changed=False
            for s in states:
                if D[s]==INF: continue
                for t in nbrs(s):
                    if D[s]+1<D[t]: D[t]=D[s]+1; changed=True
        d2=min(D[s] for s in states if s[j]==tv)
        assert d1==d2
        break
    names="PQRS"[:n]
    p=(f"There are {n} jugs: "+', '.join(f"jug {names[i]} (capacity {caps[i]} L)" for i in range(n))+f". Jug {names[big]} starts completely full and all other jugs are empty. There are no taps and no measuring marks: the only permitted move is to pour from one jug into another, and a pour continues until either the source jug is empty or the destination jug is full (you cannot stop earlier or pour water away).\n\n"
       f"What is the minimum number of pours needed until jug {names[j]} contains exactly {tv} L?\n\n"+foot('int'))
    return Task(tid,'long-horizon-search',p,'int',str(d1),"BFS over states vs Bellman-Ford over explicitly enumerated state graph")
