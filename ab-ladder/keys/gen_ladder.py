#!/usr/bin/env python3
"""Generates the A/B ladder: tasks/, keys/answers.json, keys/code/, keys/gold/. Fixed seeds -> reproducible.
Every generator asserts that two independent computations agree before a task is emitted."""
import os, sys, json, random, shutil
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE)
from g_logic import gen_zebra, gen_kk
from g_math import *
from g_plan import gen_make, gen_route, gen_count
from g_word import gen_tank, gen_ages, gen_shop, gen_trains, gen_ledger
from g_code import gen_bug, gen_machine, gen_grid, gen_jugs

JUGS=[(19,13,7,5),(17,11,7,5),(21,13,8,5),(23,15,9,4),(22,14,9,5)]
PLAN={
 1:[('logic',lambda r,t:gen_zebra(r,t,4,3,1)),
    ('combinatorics',lambda r,t:gen_ie(r,t)),
    ('scheduling',lambda r,t:gen_make(r,t,6,2,6)),
    ('bug',lambda r,t:gen_bug(r,t,'b1',CODE)),
    ('word',lambda r,t:gen_tank(r,t)),
    ('combinatorics',lambda r,t:gen_letters(r,t,7,[2,2,1,1,1]))],
 2:[('logic',lambda r,t:gen_zebra(r,t,5,3,2)),
    ('combinatorics',lambda r,t:gen_lattice(r,t,6,6,3,3)),
    ('planning',lambda r,t:gen_route(r,t,6,12,10)),
    ('bug',lambda r,t:gen_bug(r,t,'b2',CODE)),
    ('word',lambda r,t:gen_ages(r,t)),
    ('logic',lambda r,t:gen_kk(r,t,7))],
 3:[('logic',lambda r,t:gen_zebra(r,t,5,4,3)),
    ('combinatorics',lambda r,t:gen_digits(r,t)),
    ('scheduling',lambda r,t:gen_make(r,t,8,3,8)),
    ('bug',lambda r,t:gen_bug(r,t,'b3',CODE)),
    ('word',lambda r,t:gen_shop(r,t)),
    ('combinatorics',lambda r,t:gen_comp(r,t))],
 4:[('logic',lambda r,t:gen_zebra(r,t,6,4,3)),
    ('number-theory',lambda r,t:gen_cycle(r,t)),
    ('scheduling',lambda r,t:gen_count(r,t,8,8,80)),
    ('bug',lambda r,t:gen_bug(r,t,'b4',CODE)),
    ('word',lambda r,t:gen_trains(r,t)),
    ('combinatorics',lambda r,t:gen_forb(r,t,7,11))],
 5:[('long-horizon',lambda r,t:gen_machine(r,t,9,4)),
    ('long-horizon',lambda r,t:gen_grid(r,t,11,11,0.25,4,8,36)),
    ('logic',lambda r,t:gen_zebra(r,t,6,5,3)),
    ('long-horizon',lambda r,t:gen_ledger(r,t,18,6)),
    ('long-horizon',lambda r,t:gen_jugs(r,t,JUGS,11)),
    ('bug',lambda r,t:gen_bug(r,t,'b5',CODE))],
}
CODE=os.path.join(HERE,'code')
def main():
    for d in ('code','gold'):
        shutil.rmtree(os.path.join(HERE,d),ignore_errors=True); os.makedirs(os.path.join(HERE,d))
    shutil.rmtree(os.path.join(ROOT,'tasks'),ignore_errors=True)
    answers={}; seen=set()
    for tier,items in PLAN.items():
        os.makedirs(os.path.join(ROOT,'tasks',f'tier{tier}'),exist_ok=True)
        os.makedirs(os.path.join(HERE,'gold',f'tier{tier}'),exist_ok=True)
        for m,(cat,fn) in enumerate(items,1):
            tid=f'tier{tier}/task{m}'
            rng=random.Random(f'ados-ab-ladder-v1/{tid}')
            T=fn(rng,tid)
            assert T.prompt not in seen; seen.add(T.prompt)
            assert 'ADOS' not in T.prompt and 'ANSWER:' in T.prompt
            open(os.path.join(ROOT,'tasks',f'tier{tier}',f'task{m}.md'),'w').write(T.prompt.strip()+'\n')
            open(os.path.join(HERE,'gold',f'tier{tier}',f'task{m}.txt'),'w').write(f"Reasoning omitted.\nANSWER: {T.answer}\n")
            answers[tid]=dict(kind=T.kind,answer=T.answer,type=T.ttype,slot=cat,verified_by=T.verified_by,meta=T.meta)
            print(tid,T.ttype,T.kind,repr(T.answer)[:40],flush=True)
    json.dump(answers,open(os.path.join(HERE,'answers.json'),'w'),indent=1)
main()
