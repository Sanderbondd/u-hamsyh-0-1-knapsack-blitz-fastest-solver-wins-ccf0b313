#!/usr/bin/env python3
"""Exact 0/1 knapsack solver for the make.fun "0/1 Knapsack Blitz" bounty.

Reads one batch of knapsack instances and writes one optimal value per case.

Input layout (per the competition rules): the batch is read from
``/input/<id>.in`` -- the only file in ``/input`` -- and the answers are
written to ``/output/<id>.out``.  When no such file exists (local testing)
the program falls back to reading standard input and writing to standard
output, using exactly the same format: a first line holding T, then for
each case a line with N and W, then N lines of weight and value.

Every case is guaranteed to meet at least one of four bounds, so the
solver picks, case by case, the exact method that is fast under the bound
the case meets:

* every usable item fits in the capacity -> the answer is the value sum;
* n * W small -> dynamic programming over capacities;
* n * (total value) small -> dynamic programming over values;
* n small -> meet in the middle (added below).

Usable means weight at most W.  Items of value 0 never help and items
heavier than W never fit, so both are dropped up front.  
Both dynamic programs are written with slice updates driven by C-level
``map`` calls, so a full table sweep costs roughly one cheap operation
per cell instead of one Python-level loop iteration per cell.
"""

import os
import sys
from itertools import repeat
from operator import add

# Sentinel weight for "value v is unreachable" in the value DP.  It is far
# above any real total weight (at most 20000 items * 10**12), so adding a
# weight to it can never wrap below a real weight.
INF = 1 << 62


def dp_by_weight(items, cap):
    """Maximum value with total weight at most ``cap``.

    ``items`` is a list of (weight, value) pairs.  ``dp[c]`` holds the best
    value achievable with capacity exactly ``c`` (unused room is fine,
    because dp is non-decreasing, so dp[cap] is the answer).  Each item is
    considered once, updating from a snapshot of the previous table, which
    is what makes the update 0/1 instead of unbounded.
    """
    dp = [0] * (cap + 1)
    for w, v in items:
        # dp[c] = max(dp[c], dp[c - w] + v) for c >= w.  The right-hand
        # side reads the table before this item, because both slices are
        # materialised before the assignment lands.
        shifted = list(map(add, dp[:cap + 1 - w], repeat(v)))
        dp[w:] = list(map(max, dp[w:], shifted))
    return dp[cap]


def dp_by_value(items, cap, total_value):
    """Maximum value with total weight at most ``cap``.

    ``dp[v]`` holds the least weight of a set worth exactly ``v`` (INF when
    no such set exists).  Same slice-update shape as dp_by_weight, but the
    table is indexed by value and the answer is the largest reachable value
    whose least weight still fits.
    """
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        shifted = list(map(add, dp[:total_value + 1 - v], repeat(w)))
        dp[v:] = list(map(min, dp[v:], shifted))
    # Scan from the top: the best value is usually near total_value.
    for value in range(total_value, -1, -1):
        if dp[value] <= cap:
            return value
    return 0


def meet_in_the_middle(items, cap):
    """Exact optimum by splitting the items into two halves.

    Every subset sum of each half is enumerated (at most 2**15 per half
    for n <= 30), the second half is reduced to its Pareto frontier --
    increasing weight with strictly increasing value -- and each subset
    of the first half is matched with the best fitting subset of the
    second half by binary search.  Subsets heavier than the capacity are
    dropped while they are built, never afterwards.
    """
    from bisect import bisect_right

    half = len(items) // 2
    first, second = items[:half], items[half:]

    def subset_sums(part):
        sums = [(0, 0)]
        for w, v in part:
            sums += [(sw + w, sv + v) for sw, sv in sums if sw + w <= cap]
        return sums

    left = subset_sums(first)
    right = subset_sums(second)
    # Pareto frontier of the right half, sorted by weight.
    right.sort()
    frontier_weights = []
    frontier_values = []
    best = -1
    for w, v in right:
        if v > best:
            frontier_weights.append(w)
            frontier_values.append(v)
            best = v
    answer = 0
    for w, v in left:
        idx = bisect_right(frontier_weights, cap - w) - 1
        if idx >= 0:
            total = v + frontier_values[idx]
            if total > answer:
                answer = total
    return answer


def pareto_frontier(items, cap):
    """Exact optimum via the list of non-dominated (weight, value) pairs.

    The frontier holds, for increasing weight, the best value achievable
    at that weight, with each pair beating every lighter pair's value.
    It is the safety net for cases where both DP tables would be too
    large and meet in the middle does not apply (the competition's bounds
    say such a case cannot occur, but crashing on one would be worse
    than working through it more slowly).
    """
    frontier = [(0, 0)]
    for w, v in items:
        new = [(fw + w, fv + v) for fw, fv in frontier if fw + w <= cap]
        merged = sorted(frontier + new)
        pruned = []
        best = -1
        for mw, mv in merged:
            if mv > best:
                pruned.append((mw, mv))
                best = mv
        frontier = pruned
    return frontier[-1][1] if frontier else 0


def solve_case(raw_items, cap):
    """Exact optimum for one case: ``raw_items`` is a list of (weight, value)."""
    if cap == 0:
        return 0
    usable = []
    total_weight = 0
    total_value = 0
    for w, v in raw_items:
        if w <= cap and v > 0:
            usable.append((w, v))
            total_weight += w
            total_value += v
    if not usable:
        return 0
    if total_weight <= cap:
        # Bound (4): everything usable fits, so take it all.
        return total_value

    # NOTE: no dominance prune here.  Dropping an item just because
    # another item is lighter and at least as valuable is unsound for
    # 0/1 knapsack: the "dominated" item can still join the dominating
    # item in the optimum (e.g. weights 4 and 6, values 40 and 30, cap
    # 10 -- the optimum takes both, worth 70).  Even same-weight items
    # must all be kept, since two of them can be taken together.
    n = len(usable)

    # Pick the cheaper table: cost is (items x table length) either way.
    # Meet in the middle wins when both tables would be huge (its cost is
    # about 2**(n/2)) and whenever it is clearly cheaper than the tables.
    cost_weight = n * cap
    cost_value = n * total_value
    if n <= 32:
        mitm_cost = 1 << ((n + 1) // 2 + 3)
        if mitm_cost < min(cost_weight, cost_value):
            return meet_in_the_middle(usable, cap)
    if min(cost_weight, cost_value) <= 4_000_000:
        if cost_weight <= cost_value:
            return dp_by_weight(usable, cap)
        return dp_by_value(usable, cap, total_value)
    # No table is affordable: fall back to the exact Pareto frontier.
    return pareto_frontier(usable, cap)


def read_batch():
    """Return (numbers_text, output_path) for this run.

    Prefers the competition's file layout; falls back to stdin/stdout.
    """
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    inputs = [name for name in names if name.endswith(".in")]
    if inputs:
        name = inputs[0]
        with open(os.path.join("/input", name), "rb") as handle:
            data = handle.read()
        stem = name[:-3]
        return data, os.path.join("/output", stem + ".out")
    return sys.stdin.buffer.read(), None


def main():
    data, out_path = read_batch()
    numbers = list(map(int, data.split()))
    if not numbers:
        return
    it = iter(numbers)
    cases = next(it)
    answers = []
    for _ in range(cases):
        n = next(it)
        cap = next(it)
        items = [(next(it), next(it)) for _ in range(n)]
        answers.append(str(solve_case(items, cap)))
    text = "\n".join(answers) + "\n"
    if out_path is None:
        sys.stdout.write(text)
    else:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w") as handle:
            handle.write(text)


if __name__ == "__main__":
    main()
