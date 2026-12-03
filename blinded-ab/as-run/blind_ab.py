#!/usr/bin/env python3
"""Blinded A/B runner: solve -> anonymise -> grade -> freeze -> (only then) unblind.

Stages (each refuses to run out of order; see PROTOCOL.md):
  init      pre-register: hash protocol/config/tasks, create the sealed ID->condition schedule
  solve     call the model (solver sees ONLY system prompt + task text; ab-ladder/keys is chmod 000 while this runs)
  anonymise build grader inputs (answer line only) + redacted full text for the blinding audit
  grade     deterministic grading of anonymised records only (does not open the sealed schedule)
  freeze    hash the scores file, log the hash, make it read-only
  unblind   verify the frozen hash, join with the sealed schedule, run analysis.py
Run: python3 blind_ab.py --run RUNDIR <stage> [--config config.json]
"""
import os, sys, json, re, time, hashlib, random, secrets, argparse, stat, subprocess, threading, datetime
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))

def sha256_file(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for ch in iter(lambda:f.read(1<<20),b''): h.update(ch)
    return h.hexdigest()
def now(): return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def log(run,msg):
    with open(os.path.join(run,'audit.log'),'a') as f: f.write(f"{now()}  {msg}\n")
    print(msg,flush=True)
def load_cfg(a):
    c=json.load(open(a.config))
    c['_ados']=a.ados_prompt; c['_control']=a.control_prompt; c['_tasks']=a.tasks_dir; c['_keys']=a.keys_dir
    return c
def task_ids(tasks_dir):
    return [f"tier{t}/task{m}" for t in range(1,6) for m in range(1,7) if os.path.exists(os.path.join(tasks_dir,f"tier{t}",f"task{m}.md"))]
def safe(tid): return tid.replace('/','_')

# ------------------------------------------------------------------ init
def stage_init(run,cfg):
    os.makedirs(run,exist_ok=True)
    if os.path.exists(os.path.join(run,'schedule.sealed.json')): sys.exit("already initialised")
    tids=task_ids(cfg['_tasks']); assert len(tids)==30,len(tids)
    manifest={t:sha256_file(os.path.join(cfg['_tasks'],t.split('/')[0],t.split('/')[1]+'.md')) for t in tids}
    json.dump(manifest,open(os.path.join(run,'task_manifest.json'),'w'),indent=1)
    rng=random.Random(secrets.randbits(64))      # schedule order and opaque ids are NOT reproducible on purpose
    sched=[]; used=set()
    for seed in cfg['seeds']:
        conds=list(cfg['conditions']); rng.shuffle(conds)
        for c in conds:
            ts=list(tids); rng.shuffle(ts)
            for t in ts:
                while True:
                    oid=secrets.token_hex(5)
                    if oid not in used: used.add(oid); break
                sched.append(dict(opaque_id=oid,cond=c,task=t,seed=seed,order=len(sched)))
    p=os.path.join(run,'schedule.sealed.json'); json.dump(sched,open(p,'w'))
    for d in ('raw','anon','anon_full'): os.makedirs(os.path.join(run,d),exist_ok=True)
    cfg_pub={k:v for k,v in cfg.items() if not k.startswith('_')}
    json.dump(cfg_pub,open(os.path.join(run,'config.used.json'),'w'),indent=1)
    log(run,f"INIT n_calls={len(sched)} conditions={list(cfg['conditions'])} seeds={cfg['seeds']}")
    log(run,f"PREREG protocol_sha256={sha256_file(os.path.join(HERE,'PROTOCOL.md'))}")
    log(run,f"PREREG config_sha256={sha256_file(os.path.join(run,'config.used.json'))}")
    log(run,f"PREREG task_manifest_sha256={sha256_file(os.path.join(run,'task_manifest.json'))}")
    log(run,f"PREREG control_prompt_sha256={sha256_file(cfg['_control'])} bytes_control={os.path.getsize(cfg['_control'])} bytes_ados={os.path.getsize(cfg['_ados'])}")
    log(run,f"SEAL schedule_sealed_sha256={sha256_file(p)}  (written before any model call)")
    os.chmod(p,0o000)      # sealed until the unblind stage

# ------------------------------------------------------------------ solve
def stage_solve(run,cfg):
    import requests
    sp=os.path.join(run,'schedule.sealed.json')
    os.chmod(sp,0o600); sched=json.load(open(sp)); os.chmod(sp,0o000)   # the solve loop needs the condition to pick the system prompt
    keys=cfg['_keys']; old=os.stat(keys).st_mode
    os.chmod(keys,0o000)                                               # keys unreadable while solving
    try:
        assert not os.access(keys,os.R_OK) or os.geteuid()==0
        log(run,"SOLVE start; answer-key directory locked (chmod 000); solver receives system prompt + task text only")
        sysps={c:(open({'ados':cfg['_ados'],'control':cfg['_control']}[c]).read() if c in('ados','control') else None) for c in cfg['conditions']}
        wrap=cfg['user_wrapper']; lock=threading.Lock()
        mt=cfg.get('max_tier',5)
        todo=[s for s in sched if int(s['task'].split('/')[0][4:])<=mt and s['cond'] in cfg['conditions'] and s['seed'] in cfg['seeds'] and not os.path.exists(os.path.join(run,'raw',s['opaque_id']+'.json'))]
        log(run,f"SOLVE todo={len(todo)}")
        def one(s):
            task=open(os.path.join(cfg['_tasks'],s['task']+'.md')).read().strip()
            msgs=([{"role":"system","content":sysps[s['cond']]}] if sysps[s['cond']] else [])+[{"role":"user","content":wrap+task}]
            opts=dict(cfg['options']); opts['seed']=s['seed']
            for attempt in range(3):
                try:
                    t0=time.time()
                    r=requests.post(cfg['ollama_url']+"/api/chat",json={"model":cfg['model'],"messages":msgs,"stream":False,"options":opts,"keep_alive":"2h"},timeout=3600).json()
                    rec=dict(opaque_id=s['opaque_id'],task=s['task'],seed=s['seed'],response=r['message']['content'],
                             tok_in=r.get('prompt_eval_count'),tok_out=r.get('eval_count'),finish=r.get('done_reason'),secs=round(time.time()-t0,1))
                    json.dump(rec,open(os.path.join(run,'raw',s['opaque_id']+'.json'),'w'))
                    with lock: print(f"done {s['order']:>3} {rec['tok_out']} tok {rec['secs']}s {rec['finish']}",flush=True)
                    return
                except Exception as e:
                    with lock: print("retry",s['order'],repr(e)[:100],flush=True)
                    time.sleep(5)
        with ThreadPoolExecutor(cfg['workers']) as ex: list(ex.map(one,todo))
        n=len(os.listdir(os.path.join(run,'raw')))
        log(run,f"SOLVE end raw_outputs={n}/{len(sched)}")
    finally:
        os.chmod(keys,old if old&0o700 else 0o700)

# ------------------------------------------------------------------ anonymise
WORD=re.compile(r"[A-Za-z][A-Za-z_\-]{3,}")
IDENT=re.compile(r"`[^`\n]{2,40}`|\b[A-Z][a-z]+[A-Z][A-Za-z]+\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]{3,}\b")
def sys_distinct_terms(cfg,task_text_all):
    a=open(cfg['_ados']).read(); b=open(cfg['_control']).read()
    wa={w.lower() for w in WORD.findall(a)}; wb={w.lower() for w in WORD.findall(b)}
    wt={w.lower() for w in WORD.findall(task_text_all)}
    terms=(wa^wb)-wt
    idents={m for m in IDENT.findall(a)+IDENT.findall(b)}
    return terms,idents
def redact(text,terms,idents):
    for m in sorted(idents,key=len,reverse=True): text=text.replace(m,'[X]')
    return re.sub(WORD,lambda m:'[X]' if m.group(0).lower() in terms else m.group(0),text)
def stage_anonymise(run,cfg):
    sys.path.insert(0,os.path.join(os.path.dirname(HERE),'ab-ladder'))
    import grade
    alltext="\n".join(open(os.path.join(cfg['_tasks'],t+'.md')).read() for t in task_ids(cfg['_tasks']))+cfg['user_wrapper']
    terms,idents=sys_distinct_terms(cfg,alltext)
    n=0
    for fn in sorted(os.listdir(os.path.join(run,'raw'))):
        r=json.load(open(os.path.join(run,'raw',fn)))
        ans=grade.extract_answer(r['response'])
        # grader-visible record: opaque id, task id, extracted answer line. Nothing else (no seed, tokens, timing, reasoning text).
        json.dump(dict(opaque_id=r['opaque_id'],task=r['task'],answer=ans),open(os.path.join(run,'anon',fn),'w'))
        open(os.path.join(run,'anon_full',r['opaque_id']+'.txt'),'w').write(redact(r['response'],terms,idents))
        n+=1
    log(run,f"ANONYMISE records={n} redaction_terms={len(terms)} redaction_identifiers={len(idents)} (term lists not saved)")

# ------------------------------------------------------------------ grade / freeze
def stage_grade(run,cfg):
    sys.path.insert(0,os.path.join(os.path.dirname(HERE),'ab-ladder'))
    import grade
    from pathlib import Path
    keys_dir=Path(cfg['_keys']); os.chmod(keys_dir,0o700)
    keys=grade.load_keys(keys_dir)
    # the grading stage never opens schedule.sealed.json (chmod 000) and sees only anon/*.json
    out={}
    for fn in sorted(os.listdir(os.path.join(run,'anon'))):
        r=json.load(open(os.path.join(run,'anon',fn)))
        text=None if r['answer'] is None else f"ANSWER: {r['answer']}"
        ok,info=grade.grade_one(keys[r['task']],text,keys_dir)
        status='ok' if r['answer'] is not None else 'no_answer_line'
        out[r['opaque_id']]=dict(task=r['task'],correct=bool(ok),status=status)
    p=os.path.join(run,'scores.json')
    if os.path.exists(p): sys.exit("scores.json exists (frozen?)")
    json.dump(out,open(p,'w'),sort_keys=True,indent=0)
    log(run,f"GRADE n={len(out)} correct={sum(v['correct'] for v in out.values())} (condition labels not consulted)")
def stage_freeze(run,cfg):
    p=os.path.join(run,'scores.json'); h=sha256_file(p)
    log(run,f"FREEZE scores_sha256={h}  (recorded BEFORE unblinding)")
    open(os.path.join(run,'scores.frozen.sha256'),'w').write(h+'\n'); os.chmod(p,0o444)
    try:
        subprocess.run(['ots','stamp',os.path.join(run,'scores.frozen.sha256')],check=True,capture_output=True,timeout=120)
        log(run,"FREEZE OpenTimestamps stamp requested for scores.frozen.sha256 (pending until Bitcoin-confirmed)")
    except Exception as e: log(run,f"FREEZE ots stamp unavailable: {type(e).__name__}")

# ------------------------------------------------------------------ unblind
def stage_unblind(run,cfg):
    h=sha256_file(os.path.join(run,'scores.json')); logged=open(os.path.join(run,'scores.frozen.sha256')).read().strip()
    if h!=logged: sys.exit("scores file changed after freezing; refusing to unblind")
    sp=os.path.join(run,'schedule.sealed.json'); os.chmod(sp,0o600)
    log(run,f"UNBLIND scores_sha256_verified={h[:16]}...; opening sealed schedule")
    import analysis
    analysis.main(run,cfg)

if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument('stage'); ap.add_argument('--run',required=True)
    ap.add_argument('--config',default=os.path.join(HERE,'config.json'))
    ap.add_argument('--ados-prompt',default=os.path.join(os.path.dirname(HERE),'prompts','ados.txt'))
    ap.add_argument('--control-prompt',default=os.path.join(os.path.dirname(HERE),'prompts','control.txt'))
    ap.add_argument('--tasks-dir',default=os.path.join(os.path.dirname(HERE),'ab-ladder','tasks'))
    ap.add_argument('--keys-dir',default=os.path.join(os.path.dirname(HERE),'ab-ladder','keys'))
    a=ap.parse_args(); cfg=load_cfg(a); run=os.path.abspath(a.run)
    sys.path.insert(0,HERE)
    {'init':stage_init,'solve':stage_solve,'anonymise':stage_anonymise,'grade':stage_grade,'freeze':stage_freeze,'unblind':stage_unblind}[a.stage](run,cfg)
