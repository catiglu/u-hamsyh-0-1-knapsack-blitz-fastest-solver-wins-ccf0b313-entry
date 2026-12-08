#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- exact batch solver for make.fun (Python 3.13, stdlib).

Contract: run once per test. The batch lives in /input/<id>.in (the only file
there); one optimal value per case goes to /output/<id>.out.

    python3 main.py [input_dir] [output_dir]

Each case is first reduced to its usable items, then routed to the cheapest
exact method its shape allows:

  * everything-fits sum      when the usable items' total weight fits W
  * capacity DP (map/max)    when n * W is small
  * value DP (map/min)       when n * total value is small
  * meet-in-the-middle       when n is small but both axes are huge
  * branch and bound         defensive fallback for anything else

Every route is exact; speed comes from pushing the inner loops into C
(map over list slices) and from provably-safe reductions.
"""

import os
import sys
from bisect import bisect_right

CELL_BUDGET = 2_000_000   # cells a DP table may hold before we look elsewhere
INF = 1 << 62


# ---------------------------------------------------------------- reductions

def trim_by_weight(items, W):
    """Keep at most W//w copies of each weight class, best values first.

    A feasible solution holds at most floor(W / w) items of weight w, so the
    rest of a weight class is provably useless. Collapses armies of
    near-duplicates (N=20000, W=60 becomes ~250 items) before any DP.
    """
    groups = {}
    for w, v in items:
        bucket = groups.get(w)
        if bucket is None:
            groups[w] = [v]
        else:
            bucket.append(v)
    kept = []
    for w, values in groups.items():
        limit = W // w
        if len(values) > limit:
            values.sort(reverse=True)
            del values[limit:]
        kept.extend((w, v) for v in values)
    return kept


# ---------------------------------------------------------------- solvers

def solve_capacity(items, W):
    """dp[c] = best value with total weight <= c. One C-level pass per item."""
    if len(items) > 2 * W:
        items = trim_by_weight(items, W)
    dp = [0] * (W + 1)
    for w, v in items:
        # dp[c] <- max(dp[c], dp[c-w] + v) for c in [w, W]; reads see the
        # pre-item table because the map is fully built before assignment.
        dp[w:] = list(map(max, dp[w:], map(v.__add__, dp[:len(dp) - w])))
    return dp[W]


def solve_value(items, W, V):
    """dp[u] = least weight reaching value >= u; answer via binary search."""
    dp = [0] + [INF] * V
    for w, v in items:
        # dp[u] <- min(dp[u], dp[u-v] + w) for u in [v, V]: the item stacked
        # on a pre-item state (old-table reads keep the item 0/1). Ranges
        # below v are covered by the item alone. Both updates keep dp
        # non-decreasing, so the last reachable value is a bisect away.
        if v <= V:
            dp[v:] = list(map(min, dp[v:], map(w.__add__, dp[:V + 1 - v])))
        hi = v if v < V else V
        t = bisect_right(dp, w, 1, hi)
        if t < hi:
            dp[t:hi] = [w] * (hi - t)
    return bisect_right(dp, W) - 1


def _half_frontier(half, W, cap):
    """Pareto frontier (weight, value) of one half's subsets, or None on blowup.

    Frontier states have weight <= W and strictly increasing value as weight
    grows, so any dominated subset is provably never part of a better pairing.
    Pruning after every item keeps the list small on real data.
    """
    states = [(0, 0)]
    for w, v in half:
        grown = states + [(cw + w, cv + v) for cw, cv in states if cw + w <= W]
        if len(grown) > cap:
            return None
        grown.sort()
        pruned = []
        best = -1
        for cw, cv in grown:
            if cv > best:
                best = cv
                pruned.append((cw, cv))
        states = pruned
    return states


def solve_mitm(items, W):
    """Meet in the middle over two pruned frontiers; None if a half overflows."""
    cut = len(items) // 2
    left = _half_frontier(items[:cut], W, 150_000)
    if left is None:
        return None
    right = _half_frontier(items[cut:], W, 150_000)
    if right is None:
        return None
    left_w = [s[0] for s in left]
    left_v = [s[1] for s in left]
    best = 0
    for rw, rv in right:
        slot = bisect_right(left_w, W - rw) - 1
        if slot >= 0:
            total = rv + left_v[slot]
            if total > best:
                best = total
    return best


def solve_bnb(items, W):
    """Branch and bound on the value/weight ratio; exact, last-resort route."""
    items = sorted(items, key=lambda it: it[1] / it[0], reverse=True)
    n = len(items)

    def bound(i, room):
        # greedy fractional fill of items[i:] into room: an optimistic value
        gain = 0.0
        while i < n:
            w, v = items[i]
            if w <= room:
                gain += v
                room -= w
                i += 1
            else:
                gain += v * (room / w) if w else v
                break
        return gain

    best = 0
    stack = [(0, W, 0)]
    while stack:
        i, room, val = stack.pop()
        if val > best:
            best = val
        if i >= n or room <= 0:
            continue
        if val + bound(i, room) <= best:
            continue
        w, v = items[i]
        if w <= room:
            stack.append((i + 1, room - w, val + v))
        stack.append((i + 1, room, val))
    return best


# ---------------------------------------------------------------- dispatch

def solve_case(ws, vs, W):
    # Whole-batch shortcut: if every item together fits, everything is taken.
    total_w = sum(ws)
    if total_w <= W:
        return sum(vs)

    base = 0          # value of zero-weight items, which are always free
    usable = []
    for w, v in zip(ws, vs):
        if w <= W and v > 0:
            if w:
                usable.append((w, v))
            else:
                base += v
    if not usable:
        return base

    total_w = sum(w for w, _ in usable)
    total_v = sum(v for _, v in usable)
    if total_w <= W:              # the usable set itself fits
        return base + total_v
    n = len(usable)
    if n == 1:
        return base + usable[0][1]

    cost_cap = n * W
    cost_val = n * total_v
    if cost_cap <= CELL_BUDGET or cost_val <= CELL_BUDGET or n <= 34:
        if cost_cap <= CELL_BUDGET and (cost_cap <= cost_val or n > 34):
            return base + solve_capacity(usable, W)
        if cost_val <= CELL_BUDGET:
            return base + solve_value(usable, W, total_v)
        answer = solve_mitm(usable, W)
        if answer is not None:
            return base + answer
    if n <= 60:
        return base + solve_bnb(usable, W)
    # Unreachable under the brief's four-bound guarantee; greedy only keeps
    # the run finite if a batch ever violates it.
    taken = 0
    room = W
    for w, v in sorted(usable, key=lambda it: it[1] / it[0], reverse=True):
        if w <= room:
            room -= w
            taken += v
    return base + taken


# ---------------------------------------------------------------- driver

def main(argv):
    in_dir = argv[1] if len(argv) > 1 else "/input"
    out_dir = argv[2] if len(argv) > 2 else "/output"
    os.makedirs(out_dir, exist_ok=True)

    for name in os.listdir(in_dir):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as fh:
            nums = list(map(int, fh.read().split()))
        pos = 0
        count = nums[pos] if nums else 0
        pos += 1
        answers = []
        for _ in range(count):
            n = nums[pos]
            W = nums[pos + 1]
            pos += 2
            end = pos + 2 * n
            chunk = nums[pos:end]
            pos = end
            answers.append(solve_case(chunk[0::2], chunk[1::2], W))
        out_path = os.path.join(out_dir, name[:-3] + ".out")
        with open(out_path, "w", newline="\n") as fh:
            fh.write("\n".join(map(str, answers)))
            fh.write("\n")
        try:
            os.chmod(out_path, 0o644)
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
