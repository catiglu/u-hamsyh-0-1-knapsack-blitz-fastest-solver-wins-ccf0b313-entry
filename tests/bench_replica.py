#!/usr/bin/env python3
"""Replica of the ten hidden tests (f01..f10) described in competition.yaml.

Generates each batch from a fixed seed, runs main.py once per test, and
reports wall time against the hidden cap. Local wall x ~4.5 (grader lag)
plus ~0.05-0.25 s Python start must stay under each cap with margin.
"""
import os, random, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REP = os.path.join(ROOT, "tests", "replica")


def gen_f01(rng):
    cases = [
        (0, 0, [], []), (0, 7, [], []),
        (3, 0, [2, 3, 4], [5, 6, 7]),
        (3, 10, [11, 12, 40], [5, 6, 7]),
        (1, 9, [9], [4]),
        (4, 10, [3, 5, 0, 8], [0, 0, 7, 0]),
        (4, 20, [5, 5, 5, 5], [9, 3, 7, 1]),
        (4, 10, [5, 6, 5, 5], [9, 10, 4, 4]),
        (3, 10, [6, 6, 5], [11, 11, 9]),
        (6, 10**18, [10**12, 5, 10**11, 7, 3, 1], [10**9, 2, 10**8, 9, 4, 6]),
        (4, 5 * 10**12, [10**12, 10**12, 3 * 10**12, 10**11], [10**9, 3, 2 * 10**9, 7]),
        (8, 37, [6, 9, 11, 12, 13, 15, 3, 8], [40, 55, 61, 66, 70, 78, 15, 44]),
        (10, 480, [51, 52, 53, 54, 55, 56, 57, 58, 59, 60],
                  [10**8 + 1, 10**8 + 2, 10**8 + 3, 10**8 + 5, 10**8 + 8,
                   10**8 + 13, 10**8 + 21, 10**8 + 34, 10**8 + 55, 10**8 + 89]),
        (5, 100, [30, 31, 32, 33, 34], [41, 42, 43, 44, 45]),
        (12, 60, [1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233],
                 [1, 4, 9, 16, 25, 36, 49, 64, 81, 100, 121, 144]),
        (7, 123456789, [10**9, 2 * 10**9, 3 * 10**9, 5 * 10**9, 7 * 10**9, 11 * 10**9, 13 * 10**9],
                       [10**8, 3 * 10**8, 6 * 10**8, 10**9, 3 * 10**9, 6 * 10**9, 10**10]),
    ]
    return cases


def gen_f02(rng):
    cases = []
    for _ in range(1500):
        n = rng.randint(1, 12)
        W = rng.randint(0, 60)
        ws = [rng.randint(1, 40) for _ in range(n)]
        vs = [rng.randint(0, 100) for _ in range(n)]
        cases.append((n, W, ws, vs))
    return cases


def gen_f03(rng):
    cases = []
    for kind in range(3):
        n = 15000
        if kind == 2:
            # 5,000 items heavier than W = 9e11; the 10,000 light ones must
            # all fit together, as the brief promises.
            ws = [rng.randint(9 * 10**11 + 1, 10**12) for _ in range(5000)] + \
                 [rng.randint(1, 8 * 10**7) for _ in range(10000)]
            vs = [rng.randint(1, 10**9) for _ in range(n)]
            cases.append((n, 9 * 10**11, ws, vs))
            continue
        ws = [rng.randint(1, 10**12) for _ in range(n)]
        vs = [rng.randint(1, 10**9) for _ in range(n)]
        if kind == 0:
            cases.append((n, sum(ws), ws, vs))
        elif kind == 1:
            cases.append((n, 10**18, ws, vs))
        else:
            for i in range(5000):
                ws[i] = 9 * 10**11 + rng.randint(1, 10**12 - 9 * 10**11)
            cases.append((n, 9 * 10**11, ws, vs))
    return cases


def gen_f04(rng):
    n = 20000
    ws = [rng.randint(4001, 10**12) for _ in range(n)]
    for i in rng.sample(range(n), 250):
        ws[i] = rng.randint(1, 4000)
    vs = [rng.randint(0, 10**9) for _ in range(n)]
    return [(n, 4000, ws, vs)]


def gen_f05(rng):
    cases = []
    for _ in range(10):
        n = rng.randint(40, 80); W = rng.randint(200, 500)
        cases.append((n, W, [rng.randint(1, 2000) for _ in range(n)],
                            [rng.randint(0, 10**9) for _ in range(n)]))
    for _ in range(10):
        n = rng.randint(40, 80)
        cases.append((n, rng.randint(200, 500),
                      [rng.randint(10**8, 10**12) for _ in range(n)],
                      [rng.randint(0, 10) for _ in range(n)]))
    for _ in range(10):
        n = rng.randint(12, 26)
        ws = [rng.randint(10**11, 10**12) for _ in range(n)]
        vs = [rng.randint(10**8, 10**9) for _ in range(n)]
        cases.append((n, int(sum(ws) * rng.uniform(0.4, 0.6)), ws, vs))
    for _ in range(10):
        n = rng.randint(50, 300)
        ws = [rng.randint(1, 10**6) for _ in range(n)]
        cases.append((n, rng.choice([sum(ws), 10**18]), ws,
                            [rng.randint(0, 10**9) for _ in range(n)]))
    return cases


def gen_f06(rng):
    cases = []
    for n in (26, 28, 30):
        ws = [rng.randint(10**11, 10**12) for _ in range(n)]
        vs = [rng.randint(10**8, 10**9) for _ in range(n)]
        if n == 28:
            vs = [min(10**9, int(w / 1000) + rng.randint(-5, 5)) for w in ws]
        cases.append((n, int(sum(ws) * rng.uniform(0.4, 0.6)), ws, vs))
    return cases


def gen_f07(rng):
    n, W = 150, 8000
    ws = [rng.randint(1, 4000) for _ in range(n)]
    vs = [w + 800 + rng.randint(-5, 5) for w in ws]
    return [(n, W, ws, vs)]


def gen_f08(rng):
    n = 20000
    ws = [rng.randint(1, 60) for _ in range(n)]
    vs = [rng.randint(0, 10**9) for _ in range(n)]
    return [(n, 60, ws, vs)]


def gen_f09(rng):
    cases = []
    for _ in range(20):
        n = rng.randint(80, 120); W = rng.randint(500, 800)
        cases.append((n, W, [rng.randint(1, W // 2) for _ in range(n)],
                            [rng.randint(0, 10**6) for _ in range(n)]))
    return cases


def gen_f10(rng):
    cases = []
    for _ in range(2):
        n = 500
        ws = [rng.randint(10**9, 10**12) for _ in range(n)]
        vs = [rng.randint(1, 4) for _ in range(n)]
        cases.append((n, int(sum(ws) * 0.3), ws, vs))
    return cases


SPECS = [
    ("f01-edges", gen_f01, 1.0), ("f02-small", gen_f02, 1.5),
    ("f03-allfit", gen_f03, 1.5), ("f04-fewusable", gen_f04, 1.5),
    ("f05-mixed", gen_f05, 1.5), ("f06-mitm", gen_f06, 1.6),
    ("f07-vplusw", gen_f07, 1.6), ("f08-w60", gen_f08, 1.6),
    ("f09-mid", gen_f09, 1.6), ("f10-fewvalues", gen_f10, 1.6),
]


def write_batch(name, cases):
    d = os.path.join(REP, name, "input")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".in"), "w", newline="\n") as fh:
        fh.write(f"{len(cases)}\n")
        for n, W, ws, vs in cases:
            fh.write(f"{n} {W}\n")
            for w, v in zip(ws, vs):
                fh.write(f"{w} {v}\n")
    return d


def main():
    rng = random.Random(20260417)
    total = 0.0
    for name, gen, cap in SPECS:
        d = write_batch(name, gen(rng))
        out = os.path.join(REP, name, "out")
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), d, out],
                           capture_output=True, text=True)
        dt = time.perf_counter() - t0
        total += dt
        flag = "OK " if r.returncode == 0 and dt * 4.5 + 0.25 <= cap else "SLOW"
        print(f"{name:14s} {dt*1000:7.0f}ms  x4.5+0.25={dt*4.5+0.25:4.1f}s / cap {cap}s  {flag} rc={r.returncode}")
        if r.returncode:
            print(r.stderr[-400:])
    print(f"total local {total*1000:.0f}ms")


if __name__ == "__main__":
    main()
