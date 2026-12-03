"""Exercise 4: generalised Mastermind -- k colours, p pegs.

Matrix-free: feedback is computed on demand, so memory is O(k^p) instead of
O((k^p)^2). For 8x5 the full table would be 8^10 = 2^30 entries (1 GiB even at
one byte each, ~8 GiB as a Python list); see SOLUTIONS.md exercise 4.

The guess pool defaults to ALL k^p codes, not just the surviving candidates S:
restricting it to S is cheaper but breaks Knuth's 5-guess guarantee (measured
worst case 6 instead of 5 on the 6x4 game).
"""
from itertools import product


def feedback(g, s, p):
    black = 0
    g_cnt = {}
    s_cnt = {}
    for i in range(p):
        if g[i] == s[i]:
            black += 1
        else:
            g_cnt[g[i]] = g_cnt.get(g[i], 0) + 1
            s_cnt[s[i]] = s_cnt.get(s[i], 0) + 1
    white = 0
    for c, n in g_cnt.items():
        m = s_cnt.get(c)
        if m:
            white += n if n < m else m
    return black, white


def minimax_guess(cand, p, pool):
    """Least-worst next guess. Full bipartite scan cand x pool: |S|*|pool|*p."""
    best_key = None
    best = cand[0]
    inc = set(cand)
    for g in pool:
        buckets = {}
        worst = 0
        for s in cand:
            f = feedback(g, s, p)
            v = buckets.get(f, 0) + 1
            buckets[f] = v
            if v > worst:
                worst = v
        key = (worst, 0 if g in inc else 1, len(buckets), g)
        if best_key is None or key < best_key:
            best_key, best = key, g
    return best


def split_guess(p, k):
    """A decent opening guess: pair the colours up so every colour is tested
    twice -- AABB for 4 pegs, AABBC for 5. (Why that beats AAAA: see the write-up.)
    Falls back to plain round-robin when there are fewer colours than pairs."""
    g = [i // 2 for i in range(p)]
    if k == 0 or max(g) >= k:
        g = [i % k for i in range(p)]
    return tuple(g)


def play(secret, k, p, first=None, restrict_to_cand=False, max_guesses=12):
    """One game. restrict_to_cand=False is the correct default -- see module docstring."""
    codes = list(product(range(k), repeat=p))
    cand = list(codes)
    if first is not None and len(first) != p:
        # a 4-peg opening guess is meaningless in a 5-peg game
        raise ValueError(f"first guess {first} has {len(first)} pegs, game uses {p}")
    guess = first if first is not None else split_guess(p, k)
    path = []
    while True:
        b, w = feedback(guess, secret, p)
        path.append((guess, f"{b}B{w}W", len(cand)))
        if b == p:                      # solved: only p blacks wins, NOT b+w==p
            return path
        if len(path) >= max_guesses:
            raise RuntimeError("budget blown")
        cand = [s for s in cand if feedback(guess, s, p) == (b, w)]
        pool = cand if restrict_to_cand else codes
        guess = minimax_guess(cand, p, pool)


if __name__ == "__main__":
    import random, time
    random.seed(7)
    # (8,5) is deliberately NOT in this list: one minimax step there costs ~450 s
    # in pure Python. See cost.py for the measured numbers -- that IS exercise 3.
    for k, p, trials in [(6, 4, 10), (5, 5, 3), (8, 4, 2)]:
        n = k ** p
        opening = "".join(chr(65 + c) for c in split_guess(p, k))
        print(f"\nk={k} p={p}  (|S| = {n})  opening guess = {opening}")
        results = []
        t0 = time.time()
        for _ in range(trials):
            sec = tuple(random.randrange(k) for _ in range(p))
            results.append(len(play(sec, k, p)))
        dt = time.time() - t0
        print(f"  guesses per secret (sample of {trials}): {results}"
              f"   worst={max(results)}   {dt:.1f}s")
    try:
        play((0, 0, 0, 0, 0), 8, 5, first=tuple(range(4)))
    except ValueError as e:
        print(f"\n4-peg guess into a 5-peg game -> ValueError: {e}")
