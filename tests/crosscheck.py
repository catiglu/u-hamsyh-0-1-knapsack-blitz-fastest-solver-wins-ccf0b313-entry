#!/usr/bin/env python3
"""Independent reference check of replica answers.

Reference solvers are deliberately naive (textbook DPs, brute force, and the
entry's own B&B as a second exact algorithm for MITM-sized cases).
"""
import os
import random
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "tests", "replica")
sys.path.insert(0, ROOT)


def ref_capacity(ws, vs, W):
    dp = [0] * (W + 1)
    for w, v in zip(ws, vs):
        if w <= W:
            for c in range(W, w - 1, -1):
                cand = dp[c - w] + v
                if cand > dp[c]:
                    dp[c] = cand
    return dp[W]


def ref_value(ws, vs, W):
    V = sum(v for v in vs if v > 0)
    INF = float("inf")
    dp = [0] + [INF] * V
    for w, v in zip(ws, vs):
        if v <= 0 or w > W:
            continue
        for u in range(V, v - 1, -1):
            if dp[u - v] + w < dp[u]:
                dp[u] = dp[u - v] + w
    best = 0
    for u in range(V, -1, -1):
        if dp[u] <= W:
            best = u
            break
    return best


def ref_bnb(ws, vs, W):
    import main as M
    base = sum(v for w, v in zip(ws, vs) if w == 0 and v > 0)
    items = [(w, v) for w, v in zip(ws, vs) if 0 < w <= W and v > 0]
    return base + M.solve_bnb(items, W)


def parse(name):
    p = os.path.join(REP, name, "input", name + ".in")
    nums = list(map(int, open(p).read().split()))
    pos, cases = 0, []
    T = nums[pos]; pos += 1
    for _ in range(T):
        n, W = nums[pos], nums[pos + 1]
        pos += 2
        chunk = nums[pos:pos + 2 * n]
        pos += 2 * n
        cases.append((chunk[0::2], chunk[1::2], W))
    return cases


def ref_mitm2(ws, vs, W):
    """Independent MITM: high/low bit split, sort+two-pointer merge."""
    base = sum(v for w, v in zip(ws, vs) if w == 0 and v > 0)
    items = [(w, v) for w, v in zip(ws, vs) if 0 < w <= W and v > 0]
    n = len(items)
    h1 = n // 2
    left, right = items[:h1], items[h1:]

    def frontier(sub):
        fr = [(0, 0)]
        for w, v in sub:
            fr += [(cw + w, cv + v) for cw, cv in fr if cw + w <= W]
        fr.sort()
        out = []
        best = -1
        for cw, cv in fr:
            if cv > best:
                out.append((cw, cv))
                best = cv
        return out

    L, R = frontier(left), frontier(right)
    best, j = 0, len(R) - 1
    for cw, cv in L:
        while j >= 0 and R[j][0] + cw > W:
            j -= 1
        if j < 0:
            break
        if cv + R[j][1] > best:
            best = cv + R[j][1]
    return base + best


def ref_f05(i):
    ws, vs, W = parse("f05-mixed")[i]
    n = len(ws)
    if sum(ws) <= W:
        return sum(vs)
    if W <= 500 and n >= 40:
        return ref_capacity(ws, vs, W)
    if max(vs) <= 10:
        return ref_value(ws, vs, W)
    return ref_mitm2(ws, vs, W)


def my_answers(name):
    p = os.path.join(REP, name, "out", name + ".out")
    return [int(x) for x in open(p).read().split()]


REF = {
    "f01-edges": lambda i: ref_bnb(*parse("f01-edges")[i]),
    "f02-small": lambda i: ref_bnb(*parse("f02-small")[i]),
    "f03-allfit": lambda i: (lambda ws, vs, W: sum(v for w, v in zip(ws, vs) if w <= W))(*parse("f03-allfit")[i]),
    "f04-fewusable": lambda i: ref_capacity(*parse("f04-fewusable")[i]),
    "f05-mixed": lambda i: ref_f05(i),
    "f06-mitm": lambda i: ref_mitm2(*parse("f06-mitm")[i]),
    "f07-vplusw": lambda i: ref_capacity(*parse("f07-vplusw")[i]),
    "f08-w60": lambda i: ref_capacity(*parse("f08-w60")[i]),
    "f09-mid": lambda i: ref_capacity(*parse("f09-mid")[i]),
    "f10-fewvalues": lambda i: ref_value(*parse("f10-fewvalues")[i]),
}
SAMPLE = {"f02-small": 250, "f05-mixed": 40}


def main():
    bad = 0
    for name, fn in REF.items():
        cases = parse(name)
        mine = my_answers(name)
        idxs = range(len(cases)) if name not in SAMPLE else             sorted(random.Random(7).sample(range(len(cases)), SAMPLE[name]))
        for i in idxs:
            ws, vs, W = cases[i]
            want = fn(i)
            got = mine[i]
            if got != want:
                bad += 1
                print(f"MISMATCH {name}[{i}] n={len(ws)} W={W}: got {got} want {want}")
        print(f"{name:16s} checked {len(list(idxs))}/{len(cases)}")
    print("RESULT:", "ALL MATCH" if bad == 0 else f"{bad} MISMATCHES")


if __name__ == "__main__":
    main()
