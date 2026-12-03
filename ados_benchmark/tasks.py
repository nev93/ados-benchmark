"""Procedural, seeded task generator and deterministic verifiers (Phase 0 suite).

Families: grid (ARC-style), matrix (Mensa-style), logic (constraint puzzle),
jugs (resource/irreversibility planning), baba (rule-manipulation gridworld).

`build_suite(seed=DEFAULT_SEED)` is deterministic: the same seed always yields
the same tasks. `verify(task, text)` grades a model reply by parsing the last
`ANSWER:` line.
"""

from __future__ import annotations

import itertools
import json
import random
import re
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

Task = dict[str, Any]
Grid = list[list[int]]
DEFAULT_SEED = 20261130

FORMAT = "\n\nWhen you are done, end your reply with exactly one final line of the form:\nANSWER: <your answer>"


def last_answer(text: str | None) -> str | None:
    """Return the last `ANSWER:` line in `text`, or None."""
    m = re.findall(r"ANSWER\s*:\s*(.+)", text or "")
    return m[-1].strip().strip("`*").strip() if m else None


# ---------------- grid (ARC-style) ----------------
def _g_hflip(g: Grid) -> Grid:
    return [r[::-1] for r in g]


def _g_vflip(g: Grid) -> Grid:
    return g[::-1]


def _g_transpose(g: Grid) -> Grid:
    return [list(r) for r in zip(*g)]


def _g_rot90(g: Grid) -> Grid:
    return [list(r) for r in zip(*g[::-1])]


def _g_gravity(g: Grid) -> Grid:
    n = len(g)
    cols = list(zip(*g))
    out = []
    for c in cols:
        nz = [v for v in c if v]
        out.append([0] * (n - len(nz)) + nz)
    return [list(r) for r in zip(*out)]


def _g_shift(g: Grid) -> Grid:
    return [[r[-1]] + r[:-1] for r in g]


GRID_T = {
    "hflip": _g_hflip,
    "vflip": _g_vflip,
    "transpose": _g_transpose,
    "rot90": _g_rot90,
    "gravity": _g_gravity,
    "shiftwrap": _g_shift,
}


def gen_grid(rng: random.Random) -> Task:
    names = list(GRID_T) + ["recolor"]
    a, b = rng.sample(names, 2)  # composition of two transforms -> less guessable
    perm = list(range(1, 5))
    rng.shuffle(perm)
    cmap = {0: 0, **{i + 1: perm[i] for i in range(4)}}

    def f(g):
        for t in (a, b):
            g = [[cmap[v] for v in r] for r in g] if t == "recolor" else GRID_T[t](g)
        return g

    def rg():
        return [[rng.choice([0, 0, 1, 2, 3, 4]) for _ in range(4)] for _ in range(4)]

    while True:
        tr = [rg() for _ in range(3)]
        te = rg()
        # ensure every alternative single/double transform inconsistent with train is not ambiguous on test
        outs = set()
        for x, y in itertools.permutations(names, 2):

            def h(g, x=x, y=y):
                for t in (x, y):
                    g = [[cmap[v] for v in r] for r in g] if t == "recolor" else GRID_T[t](g)
                return g

            if all(h(i) == f(i) for i in tr):
                outs.add(json.dumps(h(te)))
        if len(outs) == 1 and f(te) != te:
            break
    show = lambda g: "\n".join("".join(map(str, r)) for r in g)
    p = "Each example applies the same hidden transformation to a 4x4 grid of digits.\n\n"
    for i, g in enumerate(tr):
        p += f"Example {i + 1} input:\n{show(g)}\nExample {i + 1} output:\n{show(f(g))}\n\n"
    p += f"Test input:\n{show(te)}\n\nWhat is the test output? Give the answer as four 4-digit rows separated by spaces, e.g. ANSWER: 0123 4012 0000 1111"
    return {
        "prompt": p + FORMAT,
        "solution": "".join(str(v) for r in f(te) for v in r),
        "meta": f"{a}+{b}",
    }


def ver_grid(task: Task, ans: str | None) -> bool:
    return ans is not None and "".join(re.findall(r"\d", ans)) == task["solution"]


# ---------------- matrix (Mensa-style) ----------------
MOPS = {
    "a*k+b": lambda a, b, k: a * k + b,
    "a+b*k": lambda a, b, k: a + b * k,
    "(a+b)*k": lambda a, b, k: (a + b) * k,
    "a*b-k": lambda a, b, k: a * b - k,
    "a*b+k": lambda a, b, k: a * b + k,
    "k*a-b": lambda a, b, k: k * a - b,
    "a*a+b-k": lambda a, b, k: a * a + b - k,
}


def gen_matrix(rng: random.Random) -> Task:
    while True:
        op = rng.choice(list(MOPS))
        k = rng.randint(2, 5)
        rows = [(rng.randint(2, 9), rng.randint(2, 9)) for _ in range(3)]
        fits = set()
        for o, ff in MOPS.items():
            for kk in range(1, 7):
                if all(ff(a, b, kk) == MOPS[op](a, b, k) for a, b in rows[:2]):
                    fits.add(ff(*rows[2], kk))
        if len(fits) == 1:
            break
    vals = [[a, b, MOPS[op](a, b, k)] for a, b in rows]
    p = "In this 3x3 number matrix, the third number of every row is produced from the first two numbers of that row by the same hidden rule (which may involve a hidden constant).\n\n"
    for i, r in enumerate(vals):
        p += "  ".join(str(x) for x in (r if i < 2 else r[:2] + ["?"])) + "\n"
    p += "\nWhat number replaces the '?'? Answer with just the integer."
    return {"prompt": p + FORMAT, "solution": str(vals[2][2]), "meta": f"{op},k={k}"}


def ver_matrix(task: Task, ans: str | None) -> bool:
    if ans is None:
        return False
    m = re.findall(r"-?\d+", ans)
    return bool(m) and m[0] == task["solution"]


# ---------------- logic (constraint puzzle) ----------------
NAMES = ["Ola", "Bram", "Cyn", "Dax", "Edo", "Fen", "Gia", "Hux", "Ivo", "Juno"]
PETS = ["cat", "dog", "owl", "eel", "yak", "emu"]


def gen_logic(rng: random.Random) -> Task:
    names = rng.sample(NAMES, 4)
    pets = rng.sample(PETS, 4)
    sol_p = names[:]
    rng.shuffle(sol_p)
    sol_pet = pets[:]
    rng.shuffle(sol_pet)  # house i: sol_p[i], sol_pet[i]
    pos = {n: i for i, n in enumerate(sol_p)}
    petpos = {p: i for i, p in enumerate(sol_pet)}

    def candidates():
        c = []
        for x, y in itertools.permutations(names, 2):
            c.append(("left_of", x, y))
            c.append(("adjacent", x, y))
            c.append(("not_adjacent", x, y))
        for n in names:
            for p in pets:
                c.append(("has", n, p))
                c.append(("not_has", n, p))
                c.append(("next_to_pet", n, p))
            for h in range(4):
                c.append(("not_in", n, h))
        for p in pets:
            for h in range(4):
                c.append(("pet_in", p, h))
        return c

    def holds(cl, P, Q):
        ps = {n: i for i, n in enumerate(P)}
        qs = {p: i for i, p in enumerate(Q)}
        t, x, y = cl
        if t == "left_of":
            return ps[x] < ps[y]
        if t == "adjacent":
            return abs(ps[x] - ps[y]) == 1
        if t == "not_adjacent":
            return abs(ps[x] - ps[y]) != 1
        if t == "has":
            return qs[y] == ps[x]
        if t == "not_has":
            return qs[y] != ps[x]
        if t == "next_to_pet":
            return abs(qs[y] - ps[x]) == 1
        if t == "not_in":
            return ps[x] != y
        if t == "pet_in":
            return qs[x] == y

    true = [c for c in candidates() if holds(c, sol_p, sol_pet)]
    space = [(P, Q) for P in itertools.permutations(names) for Q in itertools.permutations(pets)]
    clues = []
    rng.shuffle(true)
    # weak clues first: avoid direct "has"/"pet_in" when possible
    true.sort(key=lambda c: c[0] in ("has", "pet_in"))
    for c in true:
        nxt = [s for s in space if holds(c, *s)]
        if len(nxt) < len(space):
            clues.append(c)
            space = nxt
        if len(space) == 1:
            break
    # minimise: drop redundant clues
    allsp = [(P, Q) for P in itertools.permutations(names) for Q in itertools.permutations(pets)]
    for c in list(clues):
        rest = [d for d in clues if d != c]
        if sum(all(holds(d, *s) for d in rest) for s in allsp) == 1:
            clues = rest
    rng.shuffle(clues)
    txt = {
        "left_of": "{x} lives somewhere to the left of {y}.",
        "adjacent": "{x} and {y} live next to each other.",
        "not_adjacent": "{x} and {y} do not live next to each other.",
        "has": "{x} owns the {y}.",
        "not_has": "{x} does not own the {y}.",
        "next_to_pet": "{x} lives next to the house with the {y}.",
        "not_in": "{x} does not live in house {h}.",
        "pet_in": "The {x} lives in house {h}.",
    }
    lines = [txt[t].format(x=x, y=y, h=(y + 1 if isinstance(y, int) else "")) for t, x, y in clues]
    p = (
        f"Four houses stand in a row, numbered 1 to 4 from left to right. {', '.join(names[:3])} and {names[3]} each live in one house, "
        f"and each owns exactly one different pet: {', '.join(pets[:3])} or {pets[3]}.\n\nClues:\n"
        + "\n".join(f"{i + 1}. {l}" for i, l in enumerate(lines))
        + "\n\nGive the person in each house from house 1 to house 4, then the pet in each house from house 1 to 4, e.g. ANSWER: Ola Bram Cyn Dax | cat dog owl eel"
    )
    return {
        "prompt": p + FORMAT,
        "solution": " ".join(sol_p) + " | " + " ".join(sol_pet),
        "meta": f"{len(clues)} clues",
    }


def ver_logic(task: Task, ans: str | None) -> bool:
    if ans is None:
        return False
    norm = lambda s: re.findall(r"[a-z]+", s.lower())
    return norm(ans) == norm(task["solution"])


# ---------------- jugs (planning with irreversible-ish ops) ----------------
JOPS = ["FA", "FB", "EA", "EB", "AB", "BA"]


def jstep(s: tuple[int, int], op: str, ca: int, cb: int) -> tuple[int, int]:
    a, b = s
    if op == "FA":
        return (ca, b)
    if op == "FB":
        return (a, cb)
    if op == "EA":
        return (0, b)
    if op == "EB":
        return (a, 0)
    if op == "AB":
        t = min(a, cb - b)
        return (a - t, b + t)
    if op == "BA":
        t = min(b, ca - a)
        return (a + t, b - t)


def jbfs(ca: int, cb: int, t: int) -> str:
    seen = {(0, 0): 0}
    q = deque([(0, 0)])
    while q:
        s = q.popleft()
        if t in s:
            return seen[s]
        for o in JOPS:
            n = jstep(s, o, ca, cb)
            if n not in seen:
                seen[n] = seen[s] + 1
                q.append(n)
    return None


def gen_jugs(rng: random.Random) -> Task:
    while True:
        ca, cb = rng.sample(range(3, 14), 2)
        t = rng.randint(1, max(ca, cb) - 1)
        if t in (ca, cb):
            continue
        d = jbfs(ca, cb, t)
        if d and 5 <= d <= 10:
            break
    p = (
        f"You have jug A (capacity {ca} litres) and jug B (capacity {cb} litres), both empty, and unlimited water. "
        f"Operations: FA = fill A completely, FB = fill B completely, EA = empty A, EB = empty B, AB = pour A into B until A is empty or B is full, "
        f"BA = pour B into A until B is empty or A is full. There are no other measurements.\n\n"
        f"Goal: after your last operation, one of the jugs must contain exactly {t} litres. Use at most 14 operations.\n"
        f"Give the operation sequence separated by spaces, e.g. ANSWER: FA AB EB"
    )
    return {"prompt": p + FORMAT, "solution": f"{ca},{cb},{t}", "meta": f"min_steps={d}"}


def ver_jugs(task: Task, ans: str | None) -> bool:
    if ans is None:
        return False
    ca, cb, t = map(int, task["solution"].split(","))
    ops = re.findall(r"\b(FA|FB|EA|EB|AB|BA)\b", ans.upper())
    if not ops or len(ops) > 14:
        return False
    s = (0, 0)
    for o in ops:
        s = jstep(s, o, ca, cb)
    return t in s


# ---------------- baba (rule manipulation) ----------------
DIRS = {"U": (0, -1), "D": (0, 1), "L": (-1, 0), "R": (1, 0)}
W, H = 7, 6


def rule_on(words: dict[str, str]) -> set[tuple[int, int]]:
    inv = {v: k for k, v in words.items()}
    for (x, y), c in inv.items():
        if c == "W":
            for dx, dy in ((1, 0), (0, 1)):
                if inv.get((x + dx, y + dy)) == "I" and inv.get((x + 2 * dx, y + 2 * dy)) == "S":
                    return True
    return False


def bstep(state: tuple[Any, ...], mv: str, walls: set[tuple[int, int]]) -> tuple[Any, ...]:
    p, words = state
    words = dict(words)
    stop = rule_on(words)
    dx, dy = DIRS[mv]
    inv = {v: k for k, v in words.items()}
    nx, ny = p[0] + dx, p[1] + dy
    if not (0 <= nx < W and 0 <= ny < H):
        return state
    chain = []
    cx, cy = nx, ny
    while (cx, cy) in inv:
        chain.append((cx, cy))
        cx, cy = cx + dx, cy + dy
    if chain:
        if not (0 <= cx < W and 0 <= cy < H) or (cx, cy) in walls:
            return state
        for c in reversed(chain):
            words[inv[c]] = (c[0] + dx, c[1] + dy)
    elif stop and (nx, ny) in walls:
        return state
    return ((nx, ny), tuple(sorted(words.items())))


def bbfs(
    start: tuple[Any, ...], walls: set[tuple[int, int]], flag: tuple[int, int], maxd: int = 22
) -> str:
    seen = {start: ""}
    q = deque([start])
    while q:
        s = q.popleft()
        if s[0] == flag:
            return seen[s]
        if len(seen[s]) >= maxd:
            continue
        for m in "UDLR":
            n = bstep(s, m, walls)
            if n not in seen:
                seen[n] = seen[s] + m
                q.append(n)
    return None


def gen_baba(rng: random.Random) -> Task:
    while True:
        fx, fy = rng.randint(1, W - 2), rng.randint(1, H - 2)
        walls = {(fx + dx, fy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)}
        free = [
            (x, y) for x in range(W) for y in range(H) if (x, y) not in walls and (x, y) != (fx, fy)
        ]
        rows = [(x, y) for (x, y) in free if (x + 1, y) in free and (x + 2, y) in free]
        if not rows:
            continue
        wx, wy = rng.choice(rows)
        words = {"W": (wx, wy), "I": (wx + 1, wy), "S": (wx + 2, wy)}
        rest = [c for c in free if c not in words.values()]
        p = rng.choice(rest)
        start = (p, tuple(sorted(words.items())))
        sol = bbfs(start, walls, (fx, fy))
        if sol and 6 <= len(sol) <= 16:
            break
    grid = [["." for _ in range(W)] for _ in range(H)]
    for x, y in walls:
        grid[y][x] = "#"
    grid[fy][fx] = "F"
    grid[p[1]][p[0]] = "P"
    for k, (x, y) in words.items():
        grid[y][x] = k
    pr = (
        "A puzzle on a grid (row 1 is the top, x increases to the right):\n\n"
        + "\n".join("".join(r) for r in grid)
        + "\n\nLegend: P = you, F = flag, # = wall, . = empty, W / I / S = the word tiles WALL / IS / STOP.\n"
        "Rules of the world:\n- You move one cell per move: U (up), D (down), L (left), R (right). Moving off the grid does nothing.\n"
        "- The rule 'WALL IS STOP' is active only while the three tiles W, I, S are lined up consecutively in that order, left-to-right in one row or top-to-bottom in one column.\n"
        "- While the rule is active, walls block you. While it is not active, you can walk through walls.\n"
        "- Word tiles are pushed when you walk into them (a line of adjacent tiles moves together). A push fails (and you do not move) if the last tile would leave the grid or enter a wall.\n"
        "- You win the moment you stand on F.\n\nGive a sequence of moves that wins, e.g. ANSWER: RRUL"
    )
    return {
        "prompt": pr + FORMAT,
        "solution": json.dumps(
            {"walls": sorted(walls), "flag": [fx, fy], "p": list(p), "words": words}
        ),
        "meta": f"min_moves={len(sol)}",
    }


def ver_baba(task: Task, ans: str | None) -> bool:
    if ans is None:
        return False
    d = json.loads(task["solution"])
    walls = {tuple(w) for w in d["walls"]}
    flag = tuple(d["flag"])
    s = (tuple(d["p"]), tuple(sorted((k, tuple(v)) for k, v in d["words"].items())))
    mv = re.sub(r"[^UDLR]", "", ans.upper().replace("ANSWER", ""))
    if not mv or len(mv) > 40:
        return False
    for m in mv:
        s = bstep(s, m, walls)
        if s[0] == flag:
            return True
    return False


FAMILIES: dict[str, tuple[Callable[[random.Random], Task], Callable[[Task, str | None], bool]]] = {
    "grid": (gen_grid, ver_grid),
    "matrix": (gen_matrix, ver_matrix),
    "logic": (gen_logic, ver_logic),
    "jugs": (gen_jugs, ver_jugs),
    "baba": (gen_baba, ver_baba),
}


def build_suite(seed: int = DEFAULT_SEED, per_family: int = 6) -> list[Task]:
    """Return `per_family` tasks from each family, generated with `seed`."""
    rng = random.Random(seed)
    out = []
    for fam, (g, _) in FAMILIES.items():
        for i in range(per_family):
            t = g(rng)
            t.update(id=f"{fam}-{i:02d}", family=fam)
            out.append(t)
    return out


def verify(task: Task, text: str | None) -> bool:
    """Return True if the last ANSWER line in `text` solves `task`."""
    return FAMILIES[task["family"]][1](task, last_answer(text))


def reference_answer(task: Task) -> str:
    """Return a canonical official solution string for `task` (used in self-tests)."""
    family = task["family"]
    if family == "grid":
        sol = task["solution"]
        return " ".join(sol[i : i + 4] for i in range(0, 16, 4))
    if family in ("matrix", "logic"):
        return task["solution"]
    if family == "jugs":
        ca, cb, target = map(int, task["solution"].split(","))
        seen: dict[tuple[int, int], str] = {(0, 0): ""}
        queue: deque[tuple[int, int]] = deque([(0, 0)])
        while queue:
            state = queue.popleft()
            if target in state:
                return " ".join(seen[state].split())
            for op in JOPS:
                nxt = jstep(state, op, ca, cb)
                if nxt not in seen:
                    seen[nxt] = seen[state] + " " + op
                    queue.append(nxt)
        raise RuntimeError(f"no jug plan for {task['id']}")
    data = json.loads(task["solution"])
    start = (
        tuple(data["p"]),
        tuple(sorted((k, tuple(v)) for k, v in data["words"].items())),
    )
    walls = {tuple(w) for w in data["walls"]}
    return bbfs(start, walls, tuple(data["flag"]))


def write_suite(path: str | Path, seed: int = DEFAULT_SEED, per_family: int = 6) -> list[Task]:
    """Build the suite, write it as JSON, and return it."""
    suite = build_suite(seed=seed, per_family=per_family)
    Path(path).write_text(json.dumps(suite, indent=1) + "\n", encoding="utf-8")
    return suite
