"""Exact Knuth minimax over the whole 6x4 game tree.

Memoises the minimax choice on the candidate set, so each distinct
consistent-set is analysed once instead of once per secret. That turns a
1296-secret enumeration into ~430 distinct sub-problems.

Two tie-break policies are reported, because they give different (both valid)
results, and SOLUTIONS.md quotes both:

  "index"    -- among equally-good guesses prefer one that is still a viable
                answer, then the lowest code index. Knuth's informal choice.
  "distinct" -- among equally-good guesses prefer the one that splits S into
                the most distinct feedback buckets.

The 5-guess bound holds under either; only the average differs.
"""
import time
from mastermind import all_codes, build_matrix

P = 4
codes = all_codes()
n = len(codes)

_t = time.time()
MAT = build_matrix(codes)
print(f"feedback matrix {n}x{n} built in {time.time() - _t:.1f}s")
print()


def solve_all(policy):
    cache = {}

    def pick(cand):
        if len(cand) == 1:
            return cand[0]
        hit = cache.get(cand)
        if hit is not None:
            return hit
        in_cand = set(cand)
        best_key = None
        best_g = cand[0]
        for g in range(n):
            row = MAT[g]
            cnt = {}
            worst = 0
            for c in cand:
                f = row[c]
                v = cnt.get(f, 0) + 1
                cnt[f] = v
                if v > worst:
                    worst = v
            if policy == "distinct":
                key = (worst, 0 if g in in_cand else 1, -len(cnt), g)
            else:
                key = (worst, 0 if g in in_cand else 1, g)
            if best_key is None or key < best_key:
                best_key, best_g = key, g
        cache[cand] = best_g
        return best_g

    hist = {}

    def walk(cand, depth):
        g = pick(cand)
        row = MAT[g]
        groups = {}
        for c in cand:
            groups.setdefault(row[c], []).append(c)
        for _ in groups.pop(5 * P, ()):     # 5*P == 4 black, 0 white
            hist[depth + 1] = hist.get(depth + 1, 0) + 1
        for members in groups.values():
            walk(tuple(members), depth + 1)

    walk(tuple(range(n)), 0)
    return hist, len(cache)


for policy in ("index", "distinct"):
    t0 = time.time()
    hist, ncached = solve_all(policy)
    total = sum(k * v for k, v in hist.items())
    print(f"policy = {policy!r}   ({time.time() - t0:.1f}s, {ncached} cached states)")
    print(f"  histogram (guesses -> secrets): {dict(sorted(hist.items()))}")
    print(f"  mean = {total / n:.4f}   worst = {max(hist)}")
    print()
