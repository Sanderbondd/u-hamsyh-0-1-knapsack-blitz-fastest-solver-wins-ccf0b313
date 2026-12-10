# 0/1 Knapsack Blitz: Fastest Solver Wins

[![bounty](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/Sanderbondd/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/Sanderbondd/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in pure Python 3.13 (standard library only).
It reads a batch of instances and writes the exact optimal value for each
case — no heuristics, no approximations. Per case it picks the fastest exact
method the case's shape allows: take-everything when all usable items fit,
dynamic programming over capacities, dynamic programming over values, or
meet-in-the-middle for small item counts, after dropping unusable and
dominated items. Both dynamic programs use C-level slice updates, so the
tables run at close to C speed per cell.

Run it locally with `python3 main.py < input.in > output.out` (or, as the
grader does, with the batch at `/input/<id>.in`, writing `/output/<id>.out`).

Optional: earn referral rewards, a second way to make money — see the
[bounty page](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313).
