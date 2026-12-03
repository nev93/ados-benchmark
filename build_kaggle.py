"""Builds kaggle/ados_phase0.py (# %% cells) and kaggle/ados_phase0.ipynb from tasks.py + prompts/."""
import json, hashlib, re, os, sys
src=open("tasks.py").read().split('if __name__=="__main__":')[0]
suite=json.load(open("suite.json"))
fp=hashlib.sha256(json.dumps([(t["id"],t["prompt"],t["solution"]) for t in suite]).encode()).hexdigest()
P={}
for k in ("cot","discovery","control","ados"):
    path=f"prompts/{k}.txt"
    if os.path.isfile(path):
        P[k]=open(path,encoding="utf-8").read()
    elif k=="ados":
        print("build_kaggle: prompts/ados.txt is not present; the notebook will omit the ADOS condition. See prompts/README.md.", file=sys.stderr)
        P[k]=None
    else:
        raise SystemExit(f"missing required prompt file {path}")
cells=[]
def md(s): cells.append(("markdown",s.strip()))
def code(s): cells.append(("code",s.strip()))
md("""# ADOS Phase 0 — matched-condition ablation (Kaggle Community Benchmarks)
Five conditions (no system prompt, structured-CoT baseline, 'discovery' baseline, length-matched neutral control, ADOS v1.0) x models x 3 seeds x 30 procedurally generated tasks with deterministic verifiers.
**Matching:** identical user prompt, temperature, reasoning setting, seed list, ONE solve attempt per item, no tools, and the same infrastructure-retry policy (API errors only, up to 3 tries) for every condition. **No output-token cap is imposed by this notebook**; tokens, cost and latency are recorded as outcomes.
Run order: cells 1–6 (setup), cell 7 (5-task PILOT), check output, then cell 8 (FULL), cell 9 (analysis).""")
code("""# 1. CONFIG — edit here only
import kaggle_benchmarks as kbench
import pandas as pd, numpy as np, json, re, time, random, itertools, hashlib, os, traceback
from collections import deque

RUN_MODE    = "pilot"    # "pilot" (5 tasks, default model) -> "full" (all MODELS) ; set "task" only before Save Task
CONDITIONS  = ["base", "cot", "discovery", "control", "ados"]
SEEDS       = [1, 2, 3]
TEMPERATURE = 1.0        # 1.0 so seeds actually differ and Anthropic extended thinking is allowed
REASONING   = "high"     # "high" | "medium" | "low" | None ; auto-falls back to None per model if unsupported
N_JOBS      = 4          # parallel threads per model run
API_RETRIES = 3          # infra retries on exceptions only (never on wrong answers), identical for all conditions
MODELS      = None       # None = auto-pick one model per family below; or e.g. ["google/gemini-...", "anthropic/claude-...", "deepseek-ai/..."]
FAMILY_PREFS = {         # substrings tried in order within each family
    "google":    ["flash", "pro"],          # cheap-first: free quota is ~$10/day, $100/month
    "anthropic": ["haiku", "sonnet", "opus"],
    "deepseek":  ["r1", "reasoner", "v3", "deepseek"],
}
OUT_DIR = "/kaggle/working" if os.path.isdir("/kaggle/working") else "."
""")
code("""# 2. AVAILABLE MODELS
available = list(kbench.llms.keys())
print(len(available), "models available:"); print("\\n".join(available))
def pick_models():
    chosen = []
    for fam, prefs in FAMILY_PREFS.items():
        cands = [m for m in available if fam in m.lower()]
        for p in prefs:
            hit = [m for m in cands if p in m.lower() and "lite" not in m.lower()]
            if hit: chosen.append(sorted(hit)[-1]); break
        else:
            if cands: chosen.append(sorted(cands)[-1])
    return chosen
if MODELS is None: MODELS = pick_models()
print("\\nUsing:", MODELS)
""")
code("# 3. TASK SUITE — procedural generator + deterministic verifiers (identical to local harness)\n"+src+
     f"\nSUITE = build_suite(seed=20261130, per_family=6)\nTASKS = {{t['id']: t for t in SUITE}}\n"
     f"_fp = hashlib.sha256(json.dumps([(t['id'],t['prompt'],t['solution']) for t in SUITE]).encode()).hexdigest()\n"
     f"assert _fp == '{fp}', 'suite differs from local harness'\nprint(len(SUITE), 'tasks; fingerprint', _fp[:16])")
_sys_items = ["    'base': None"] + [f"    {k!r}: {v!r}" for k,v in P.items() if v is not None]
_omit = [k for k,v in P.items() if v is None]
_sys_src = (
    "# 4. SYSTEM PROMPTS (ADOS is loaded only if prompts/ados.txt was present at build time)\n"
    "SYSTEM = {\n" + ",\n".join(_sys_items) + "}\n"
)
if _omit:
    _sys_src += f"CONDITIONS = [c for c in CONDITIONS if c not in {_omit!r}]\n"
    _sys_src += "print('omitted conditions (prompt not bundled):', " + repr(_omit) + ")\n"
_sys_src += "print({k: (len(v.encode()) if v else 0) for k, v in SYSTEM.items()}, 'bytes')"
code(_sys_src)
code('''# 5. ONE ITEM = one model x condition x seed x task, single solve attempt
_REASONING_OK = {}
def reasoning_for(llm):
    name = getattr(llm, "name", str(llm))
    if REASONING is None: return None
    if name not in _REASONING_OK:
        try:
            with kbench.chats.new("probe", orphan=True):
                llm.prompt("Reply with OK.", temperature=TEMPERATURE, reasoning=REASONING)
            _REASONING_OK[name] = True
        except Exception as e:
            print(f"[{name}] reasoning={REASONING!r} unsupported -> using model default ({type(e).__name__})")
            _REASONING_OK[name] = False
    return REASONING if _REASONING_OK[name] else None

@kbench.task(name="ados_phase0_item", store_task=False)
def solve_item(llm, task_id: str, cond: str, seed: int) -> dict:
    t = TASKS[task_id]; reas = reasoning_for(llm); err = None; text = ""; usage = None
    t0 = time.time()
    for attempt in range(1, API_RETRIES + 1):
        try:
            with kbench.chats.new(f"{cond}-{task_id}-s{seed}", system_instructions=SYSTEM[cond]) as chat:
                text = llm.prompt(t["prompt"], seed=seed, temperature=TEMPERATURE, reasoning=reas)
                usage = chat.usage
                traces = kbench.last_reasoning_traces()
            err = None; break
        except Exception as e:
            err = (f"{type(e).__name__}: {e} | " + traceback.format_exc().strip().splitlines()[-3])[:400]; time.sleep(10 * attempt)
    dt = time.time() - t0
    ok = (err is None) and verify(t, text)
    g = lambda f: getattr(usage, f, None) if usage is not None else None
    return dict(model=getattr(llm, "name", str(llm)), cond=cond, seed=seed, task=task_id, family=t["family"], ok=bool(ok),
                answer=(last_answer(text) or "")[:200], has_answer=last_answer(text) is not None, api_attempts=attempt, error=err,
                tok_in=g("input_tokens"), tok_out=g("output_tokens"),
                cost_usd=((g("input_tokens_cost_nanodollars") or 0) + (g("output_tokens_cost_nanodollars") or 0)) / 1e9,
                latency_s=round(dt, 1), backend_ms=g("total_backend_latency_ms"), reasoning=reas,
                reasoning_chars=len(traces) if (err is None and traces) else 0, response=text[-4000:])
''')
code('''# 6. MAIN TASK (one model per run; this is what "Save Task" / "Evaluate More Models" executes)
PILOT_IDS = ["grid-00", "matrix-00", "logic-00", "jugs-00", "baba-00"]
@kbench.task(name="ados_phase0", description="ADOS v1.0 vs matched baselines on 30 procedural abstract-reasoning tasks")
def ados_phase0(llm, pilot: bool = False) -> dict:
    ids = PILOT_IDS if pilot else list(TASKS)
    seeds = SEEDS[:1] if pilot else SEEDS
    tag = re.sub(r"[^A-Za-z0-9]+", "_", getattr(llm, "name", "model")) + ("_pilot" if pilot else "")
    path = f"{OUT_DIR}/results_{tag}.csv"
    prev = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()
    if len(prev): prev = prev[prev.error.isna()]          # RESUME: keep clean items, redo errored ones (e.g. quota ran out)
    done = set(zip(prev.task, prev.cond, prev.seed)) if len(prev) else set()
    df = pd.DataFrame([dict(task_id=i, cond=c, seed=s) for c in CONDITIONS for s in seeds for i in ids if (i, c, s) not in done])
    print(f"{tag}: {len(done)} items already done, {len(df)} to run")
    if len(df):
        df = df.sample(frac=1, random_state=0).reset_index(drop=True)   # interleave conditions so a quota cut-off hits all equally
        runs = solve_item.evaluate(llm=[llm], evaluation_data=df, n_jobs=N_JOBS, on_failure="continue")
        new = pd.DataFrame([r for r in runs.as_dataframe()["result"] if isinstance(r, dict)])
        res = pd.concat([prev, new], ignore_index=True)
    else:
        res = prev
    res.to_csv(path, index=False)
    clean = res[res.error.isna()]
    print(f"{tag}: {len(clean)} clean items, {res.error.notna().sum()} API errors (errored items are re-run next time; excluded from scores)")
    print(clean.groupby("cond")[["ok", "has_answer", "tok_out", "latency_s", "cost_usd"]].mean().round(4).to_string())
    if pilot and len(clean):
        per_item = clean.cost_usd.mean()
        print(f"\\nPROJECTED FULL RUN for this model: {len(TASKS)*len(SEEDS)*len(CONDITIONS)} items x ${per_item:.4f} = ${per_item*len(TASKS)*len(SEEDS)*len(CONDITIONS):.2f}"
              f"  (ADOS items avg ${clean[clean.cond=='ados'].cost_usd.mean():.4f}); mean latency {clean.latency_s.mean():.0f}s/item")
    return {c: float(clean[clean.cond == c].ok.mean()) if (clean.cond == c).any() else float("nan") for c in CONDITIONS}
''')
code('''# 7. PILOT — 5 tasks (1 per family) x 5 conditions x 1 seed, default model. Check: no API errors, answers parsed, cost/time sane.
if RUN_MODE == "pilot":
    pilot_run = ados_phase0.run(kbench.llm, pilot=True)
''')
code('''# 8. FULL RUN — 30 tasks x 5 conditions x 3 seeds per model (450 items/model)
if RUN_MODE == "full":
    full_runs = {}
    for m in MODELS:
        print("=" * 20, m)
        full_runs[m] = ados_phase0.run(kbench.llms[m])   # resumable: re-run this cell after a quota reset to finish errored items
elif RUN_MODE == "task":   # Save Task / "Evaluate More Models": platform swaps the model behind kbench.llm
    task_run = ados_phase0.run(kbench.llm)
''')
code('''# 9. ANALYSIS — pass rate, task-cluster bootstrap CI, paired ADOS lift vs every baseline, tokens/time/cost per task & per solve
import glob
def analyze():
    global R, T, L
    R_all = pd.concat([pd.read_csv(f) for f in glob.glob(f"{OUT_DIR}/results_*.csv") if not f.endswith("_pilot.csv")], ignore_index=True)
    print("API-errored items excluded:", int(R_all.error.notna().sum()), "of", len(R_all))
    R = R_all[R_all.error.isna()].copy()
    rng = np.random.default_rng(0); B = 5000
    def boot_mean(v):
        v = np.asarray(v, float); idx = rng.integers(0, len(v), (B, len(v))); m = v[idx].mean(1)
        return np.percentile(m, 2.5), np.percentile(m, 97.5)
    rows = []
    for (m, c), g in R.groupby(["model", "cond"]):
        per_task = g.groupby("task").ok.mean(); lo, hi = boot_mean(per_task)
        sol = g.ok.sum()
        rows.append(dict(model=m, cond=c, n=len(g), pass_rate=g.ok.mean(), ci95=f"{lo:.0%}-{hi:.0%}", no_answer=1 - g.has_answer.mean(),
                         api_err=g.error.notna().mean(), mean_tok_in=g.tok_in.mean(), mean_tok_out=g.tok_out.mean(),
                         mean_latency_s=g.latency_s.mean(), tok_out_per_solve=g.tok_out.sum() / sol if sol else np.inf,
                         usd_per_solve=g.cost_usd.sum() / sol if sol else np.inf, usd_total=g.cost_usd.sum()))
    T = pd.DataFrame(rows); print(T.round(3).to_string(index=False))
    lifts = []
    for m, g in R.groupby("model"):
        pt = g.pivot_table(index="task", columns="cond", values="ok", aggfunc="mean")
        for b in [c for c in CONDITIONS if c != "ados"]:
            if "ados" in pt and b in pt:
                d = (pt["ados"] - pt[b]).dropna(); lo, hi = boot_mean(d)
                lifts.append(dict(model=m, ados_vs=b, lift=d.mean(), ci95_lo=lo, ci95_hi=hi, survives=lo > 0))
    L = pd.DataFrame(lifts); print("\\nPaired ADOS lift (bootstrap over tasks):"); print(L.round(3).to_string(index=False))
    print("\\nPer-family pass rate:"); print(R.pivot_table(index=["model", "family"], columns="cond", values="ok").round(2).to_string())
    print("\\nVERDICT: ADOS lift survives matched conditions vs strongest baseline in every model?",
          bool(len(L)) and all(L[L.ados_vs.isin(["cot", "control"])].survives))
    print("\\nADOS failure examples:")
    for _, r in R[(R.cond == "ados") & (~R.ok)].head(6).iterrows():
        print(f"- {r.model} {r.task} s{r.seed} answer={str(r.answer)[:80]!r} err={r.error} :: {str(r.response)[-250:]!r}")
    T.to_csv(f"{OUT_DIR}/summary_table.csv", index=False); L.to_csv(f"{OUT_DIR}/summary_lifts.csv", index=False)
    R.to_csv(f"{OUT_DIR}/all_results.csv", index=False)

if [f for f in glob.glob(f"{OUT_DIR}/results_*.csv") if not f.endswith("_pilot.csv")]: analyze()
else: print("No full-run CSVs yet (pilot results are printed by cell 7).")''')
md("Final cell: designates the main task for **Save Task** (run cells 1–6 first; Save Task executes `ados_phase0` on the chosen model). Leave it un-run during interactive pilot/full runs if you only want the CSVs.")
code("%choose ados_phase0")
# write .py
py="".join((f"# %% [markdown]\n"+"\n".join("# "+l for l in s.splitlines())+"\n\n") if k=="markdown" else
           ("# %%\n"+(s.replace("%choose","# %choose") )+"\n\n") for k,s in cells)
open("kaggle/ados_phase0.py","w").write(py)
nb={"nbformat":4,"nbformat_minor":5,"metadata":{"kernelspec":{"name":"python3","display_name":"Python 3","language":"python"},"language_info":{"name":"python"}},
    "cells":[({"cell_type":"markdown","metadata":{},"source":s.splitlines(True)} if k=="markdown" else
              {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":s.splitlines(True)}) for k,s in cells]}
for i,c in enumerate(nb["cells"]): c["id"]=f"c{i:02d}"
json.dump(nb,open("kaggle/ados_phase0.ipynb","w"),indent=1)
print("built", len(cells), "cells; suite fp", fp[:16])
