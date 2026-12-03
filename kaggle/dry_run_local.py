"""Offline end-to-end test of the Kaggle notebook plumbing, with fake LLMs.

Needs the optional `kaggle-benchmarks` package. Run from the repo root:

    python3 build_kaggle.py
    python3 kaggle/dry_run_local.py

This does not call a real model and does not need prompts/ados.txt.
"""
import os, sys, random, json, runpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import kaggle_benchmarks as kbench
from kaggle_benchmarks.actors.llms import LLMChat, LLMResponse
import tasks as _TT

_FAKE_SUITE = {t["prompt"]: t for t in _TT.build_suite()}

def ref(t):
    f = t["family"]
    if f == "grid":
        return " ".join(t["solution"][i:i+4] for i in range(0, 16, 4))
    if f in ("matrix", "logic"):
        return t["solution"]
    if f == "jugs":
        ca, cb, tt = map(int, t["solution"].split(","))
        from collections import deque
        seen, q = {(0, 0): ""}, deque([(0, 0)])
        while q:
            s = q.popleft()
            if tt in s:
                return seen[s]
            for o in _TT.JOPS:
                n = _TT.jstep(s, o, ca, cb)
                if n not in seen:
                    seen[n] = seen[s] + " " + o
                    q.append(n)
        return ""
    d = json.loads(t["solution"])
    return _TT.bbfs(
        (tuple(d["p"]), tuple(sorted((k, tuple(v)) for k, v in d["words"].items()))),
        {tuple(w) for w in d["walls"]},
        tuple(d["flag"]),
    )

class Fake(LLMChat):
    def __init__(self, name, p):
        super().__init__(name=name, support_temperature=True)
        self.p = p

    def invoke(self, messages, system=None, reasoning=None, **kw):
        if "Reply with OK" in str(messages[-1].content):
            if "claude" in self.name:
                raise ValueError("no reasoning")
            return LLMResponse(content="OK")
        sys_txt = " ".join(
            str(m.content) for m in messages
            if getattr(m.sender, "role", None) == "system"
        )
        t = _FAKE_SUITE[messages[-1].content]
        rnd = random.Random(hash((t["id"], sys_txt, kw.get("seed"))))
        ok = rnd.random() < self.p
        return LLMResponse(content="thinking...\nANSWER: " + (ref(t) if ok else "0"))

fakes = {
    "google/gemini-flash-fake": Fake("google/gemini-flash-fake", 0.4),
    "anthropic/claude-sonnet-fake": Fake("anthropic/claude-sonnet-fake", 0.5),
}
kbench.llms = fakes
kbench.llm = fakes["google/gemini-flash-fake"]

nb = os.path.join(ROOT, "kaggle", "ados_phase0.py")
if not os.path.isfile(nb):
    raise SystemExit("kaggle/ados_phase0.py is missing; run python3 build_kaggle.py first")
src = open(nb, encoding="utf-8").read()
src = src.replace('OUT_DIR = "/kaggle/working"', 'OUT_DIR = "/tmp/ados-kdry"')
src = src.replace("%choose", "# %choose")
for mode in ("pilot", "full"):
    exec(compile(src.replace('"pilot"    #', f'"{mode}"    #', 1), "nb", "exec"), dict(globals()))
print("dry_run_local: ok")
