#!/usr/bin/env python3
"""Randomised cross-check of main.solve_case against brute force.

Every route (capacity DP, value DP, meet-in-the-middle, branch and bound)
must agree with exhaustive search on small instances, including the edges
the brief calls out: W = 0, zero weights, zero values, oversized items.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main as M


def brute(ws, vs, W):
    best = 0
    n = len(ws)
    for mask in range(1 << n):
        w = v = 0
        for i in range(n):
            if mask >> i & 1:
                w += ws[i]
                v += vs[i]
        if w <= W and v > best:
            best = v
    return best


def check(ws, vs, W, tag):
    got = M.solve_case(list(ws), list(vs), W)
    want = brute(ws, vs, W)
    if got != want:
        print(f"MISMATCH [{tag}] ws={ws} vs={vs} W={W}: got {got} want {want}")
        return False
    return True


def main():
    random.seed(20261208)
    bad = 0
    trials = 0
    for _ in range(1500):
        n = random.randint(0, 11)
        W = random.choice([0, 1, random.randint(0, 60), random.randint(0, 300),
                           random.randint(0, 10**18), 10**18])
        ws = [random.randint(0, 40) for _ in range(n)]
        vs = [random.randint(0, 100) for _ in range(n)]
        bad += not check(ws, vs, W, "rand")
        trials += 1
    # steer into each route: wide capacity DP, tall value DP, mitm, bnb
    for _ in range(150):
        n = random.randint(12, 14)
        ws = [random.randint(1, 9) for _ in range(n)]
        vs = [random.randint(1, 9) for _ in range(n)]
        bad += not check(ws, vs, random.randint(20, 90), "cap")
        bad += not check(ws, [random.randint(1, 6) for _ in range(n)],
                         random.randint(50, 400), "val")
        bad += not check([random.randint(1, 10**12) for _ in range(n)],
                         [random.randint(0, 10**9) for _ in range(n)],
                         random.randint(1, 10**13), "big")
        trials += 3
    # hand edges from the brief
    edges = [
        ([], [], 0), ([], [], 10**18),
        ([5], [7], 0), ([5], [7], 4), ([5], [7], 5),
        ([0, 0], [3, 4], 0), ([0, 2], [3, 4], 2),
        ([3, 4], [5, 6], 7), ([1, 1, 1], [0, 0, 0], 2),
        ([60], [100], 59), ([2, 2, 2], [5, 5, 5], 4),
    ]
    for ws, vs, W in edges:
        bad += not check(ws, vs, W, "edge")
        trials += 1
    print(f"{trials} trials, {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
