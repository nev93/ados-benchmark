"""Exact, dependency-free paired statistics for small A/B task sets.

This module is a cross-check for the Monte-Carlo routines in ``blinded_analysis``.
It is short on purpose, so every line can be read and explained:

* ``paired_diffs``   - per-task difference in accuracy, condition A minus B.
* ``exact_signflip`` - two-sided sign-flip test computed by full enumeration.
* ``min_p``          - the smallest p-value a design with n untied tasks can reach.
* ``detectable``     - which "A better on w tasks, B better on l tasks" splits
                       reach p < alpha, for a given number of tasks.

Uses only the standard library.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import product


def paired_diffs(a: Sequence[float], b: Sequence[float]) -> list[float]:
    """Task-level differences a[i] - b[i]. Both lists must be in the same task order."""
    if len(a) != len(b):
        raise ValueError("a and b must have one value per task")
    return [x - y for x, y in zip(a, b, strict=True)]


def exact_signflip(d: Sequence[float], tol: float = 1e-12) -> float:
    """Two-sided exact sign-flip p-value for the mean of paired differences ``d``.

    Under the null hypothesis (no difference between conditions) each task's
    difference is equally likely to have either sign. We list all 2**n sign
    patterns, recompute |mean| for each, and count how many are at least as
    extreme as the observed |mean|. Tied tasks (d = 0) flip to 0, so they
    never change the statistic. Limited to n <= 20 (about one million patterns).
    """
    n = len(d)
    if n == 0:
        return 1.0
    if n > 20:
        raise ValueError("exact enumeration is limited to 20 tasks")
    observed = abs(sum(d)) / n
    hits = 0
    for signs in product((1.0, -1.0), repeat=n):
        stat = abs(sum(s * x for s, x in zip(signs, d, strict=True))) / n
        if stat >= observed - tol:
            hits += 1
    return hits / 2**n


def min_p(n_untied: int) -> float:
    """Smallest two-sided p reachable when ``n_untied`` tasks differ and all favour one side.

    Only the all-one-way pattern and its mirror image are that extreme, so p = 2 / 2**n.
    """
    if n_untied <= 0:
        return 1.0
    return min(1.0, 2 / 2**n_untied)


def detectable(n_tasks: int, alpha: float = 0.05) -> list[tuple[int, int, float]]:
    """All (wins, losses, p) with wins >= losses whose exact p < alpha.

    Assumes one seed, so each task's difference is +1, -1 or 0 (a tie).
    Ties are left out of the enumeration because they cannot move the statistic.
    Limited to n_tasks <= 20, like ``exact_signflip``.
    """
    out = []
    for wins in range(n_tasks + 1):
        for losses in range(min(wins, n_tasks - wins) + 1):
            d = [1.0] * wins + [-1.0] * losses
            p = exact_signflip(d) if d else 1.0
            if p < alpha:
                out.append((wins, losses, p))
    return out
