"""Post-unblinding analysis. Called by blind_ab.py unblind after the scores hash has been verified."""
import json, os, math, random, re, collections
import numpy as np

def wilson(k,n,z=1.96):
    if n==0: return (float('nan'),)*2
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return c-h,c+h

def boot_ci(x,B=20000,seed=7):
    rng=np.random.default_rng(seed); x=np.asarray(x,float); n=len(x)
    m=x[rng.integers(0,n,(B,n))].mean(1); return float(np.percentile(m,2.5)),float(np.percentile(m,97.5))

def signflip_p(d,B=200000,seed=11):
    """two-sided Monte-Carlo sign-flip permutation test on the mean of per-task paired differences"""
    d=np.asarray(d,float); rng=np.random.default_rng(seed); obs=abs(d.mean())
    s=rng.choice([-1.0,1.0],(B,len(d)))
    return float(((np.abs((s*d).mean(1))>=obs-1e-12).sum()+1)/(B+1))

def tier(t): return int(t.split('/')[0][4:])

def leak_audit(run,rows):
    """Can a simple classifier tell ADOS from CONTROL outputs from the redacted text alone? 5-fold CV, repeated; multinomial NB on binary word features."""
    docs=[];y=[]
    for r in rows:
        if r['cond'] not in('ados','control'): continue
        docs.append(open(os.path.join(run,'anon_full',r['opaque_id']+'.txt')).read()); y.append(1 if r['cond']=='ados' else 0)
    tok=lambda s:set(re.findall(r"[a-z0-9\[\]_]+",s.lower()))
    T=[tok(d) for d in docs]; y=np.array(y); n=len(y)
    res=[]
    for rep in range(5):
        idx=np.random.default_rng(rep).permutation(n); folds=np.array_split(idx,5); correct=0
        for f in folds:
            tr=np.setdiff1d(idx,f); cnt=[collections.Counter(),collections.Counter()]; nd=[0,0]
            for i in tr: cnt[y[i]].update(T[i]); nd[y[i]]+=1
            vocab=set(cnt[0])|set(cnt[1])
            for i in f:
                lp=[math.log((nd[c]+1)/(len(tr)+2)) for c in (0,1)]
                for w in T[i]:
                    if w in vocab:
                        for c in (0,1): lp[c]+=math.log((cnt[c][w]+1)/(nd[c]+2))
                correct+=int((lp[1]>lp[0])==bool(y[i]))
        res.append(correct/n)
    acc=float(np.mean(res)); k=int(round(acc*n))
    return dict(n=n,cv_accuracy=acc,wilson95=wilson(k,n),chance=0.5)

def main(run,cfg):
    sched=json.load(open(os.path.join(run,'schedule.sealed.json')))
    scores=json.load(open(os.path.join(run,'scores.json')))
    raw={}
    for fn in os.listdir(os.path.join(run,'raw')):
        r=json.load(open(os.path.join(run,'raw',fn))); raw[r['opaque_id']]=r
    rows=[]
    for s in sched:
        o=s['opaque_id']
        if o in scores:
            rows.append(dict(s,correct=scores[o]['correct'],status=scores[o]['status'],tok_out=raw[o]['tok_out'],finish=raw[o]['finish'],secs=raw[o]['secs']))
    mt=cfg.get('max_tier',5); rows=[r for r in rows if tier(r['task'])<=mt and r['cond'] in cfg['conditions'] and r['seed'] in cfg['seeds']]
    ntask=len({r['task'] for r in rows})
    # only complete seed blocks (all conditions x all tasks) enter the analysis (pre-registered)
    cnt=collections.Counter(r['seed'] for r in rows); full=len(cfg['conditions'])*ntask
    keep={sd for sd,n in cnt.items() if n==full}
    out_seeds=sorted(keep); rows=[r for r in rows if r['seed'] in keep]; cfg=dict(cfg,seeds=out_seeds)
    conds=list(cfg['conditions']); tasks=sorted({r['task'] for r in rows},key=lambda t:(tier(t),int(t.split('task')[1])))
    # task-level means per condition (seeds averaged) -> cluster unit = task
    tm={c:np.array([np.mean([r['correct'] for r in rows if r['cond']==c and r['task']==t]) for t in tasks]) for c in conds}
    out=dict(model=cfg['model'],n_tasks=len(tasks),seeds=cfg['seeds'],n_outputs=len(rows),conditions={},contrasts={},tiers={})
    L=[]
    L.append(f"# Results (unblinded after scores were frozen)\n\nModel: {cfg['model_source']}. Tasks: {len(tasks)} (tiers 1-{cfg.get("max_tier",5)}). Seeds per task per condition: {len(cfg['seeds'])}. Outputs graded: {len(rows)}.\n")
    L.append("## Accuracy per condition (accuracy over all graded outputs; 95% CI = bootstrap over tasks)\n")
    L.append("| condition | correct / outputs | accuracy | 95% CI (task bootstrap) | mean output tokens | truncated at token cap | no ANSWER line |\n|---|---|---|---|---|---|---|")
    for c in conds:
        rr=[r for r in rows if r['cond']==c]; k=sum(r['correct'] for r in rr); n=len(rr)
        lo,hi=boot_ci(tm[c]); wl=wilson(k,n)
        tr=sum(r['finish']=='length' for r in rr)/n; na=sum(r['status']!='ok' for r in rr)/n
        mt=float(np.mean([r['tok_out'] for r in rr]))
        out['conditions'][c]=dict(correct=k,n=n,acc=k/n,ci_task_bootstrap=[lo,hi],wilson=list(wl),mean_tok_out=mt,truncated=tr,no_answer=na)
        L.append(f"| {c} | {k}/{n} | {100*k/n:.1f}% | {100*lo:.1f}% – {100*hi:.1f}% | {mt:.0f} | {100*tr:.0f}% | {100*na:.0f}% |")
    L.append(f"\n## Paired contrasts (difference in task-level accuracy; {len(tasks)} tasks; two-sided sign-flip permutation test, 200k draws)\n")
    L.append("| contrast | mean diff (pp) | 95% CI (task bootstrap) | p | tasks A better / B better / tie |\n|---|---|---|---|---|")
    pairs=[tuple(cfg['primary_contrast'])]+[p for p in (('ados','base'),('control','base')) if p[0] in conds and p[1] in conds]
    for a,b in pairs:
        d=tm[a]-tm[b]; lo,hi=boot_ci(d); p=signflip_p(d)
        w=int((d>1e-9).sum()); l=int((d<-1e-9).sum()); t=len(d)-w-l
        out['contrasts'][f"{a}-{b}"]=dict(diff=float(d.mean()),ci=[lo,hi],p=p,better=w,worse=l,tie=t)
        L.append(f"| {a} − {b}{' (PRIMARY)' if (a,b)==pairs[0] else ' (secondary)'} | {100*d.mean():+.1f} | {100*lo:+.1f} to {100*hi:+.1f} | {p:.3f} | {w} / {l} / {t} |")
    L.append("\n## By tier (accuracy over outputs)\n")
    L.append("| tier | "+" | ".join(conds)+" |\n|---|"+"---|"*len(conds))
    for t in range(1,cfg.get('max_tier',5)+1):
        cells=[]
        for c in conds:
            rr=[r for r in rows if r['cond']==c and tier(r['task'])==t]; k=sum(r['correct'] for r in rr)
            cells.append(f"{k}/{len(rr)} ({100*k/len(rr):.0f}%)"); out['tiers'][f"{c}/tier{t}"]=[k,len(rr)]
        L.append(f"| {t} | "+" | ".join(cells)+" |")
    L.append("\n## Tasks solved at least once per condition\n")
    for c in conds: L.append(f"- {c}: {int((tm[c]>0).sum())} of {len(tasks)} tasks solved in >=1 of {len(cfg['seeds'])} seeds; solved in all seeds: {int((tm[c]>0.999).sum())}")
    leak=leak_audit(run,rows); out['leak_audit']=leak
    L.append(f"\n## Blinding audit\n\n- Grader-visible record: opaque id, task id and the extracted ANSWER line only (no reasoning text, seed, token counts, timings).\n- Free-text leakage test (ADOS vs control, redacted full outputs, naive-Bayes 5-fold CV x5, n={leak['n']}): accuracy {100*leak['cv_accuracy']:.1f}% (Wilson 95% {100*leak['wilson95'][0]:.0f}–{100*leak['wilson95'][1]:.0f}%; chance 50%). "
             + ("Condition remained **identifiable from redacted reasoning text**: a text-reading judge would NOT have been blind." if leak['wilson95'][0]>0.55 else "No clear text-based identifiability above chance."))
    json.dump(out,open(os.path.join(run,'results.json'),'w'),indent=1)
    open(os.path.join(run,'results.md'),'w').write("\n".join(L)+"\n"); print("\n".join(L))
