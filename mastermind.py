"""Knuth's minimax Mastermind -- reference implementation for the homework."""

from itertools import product

K = 6      # colors
P = 4      # pegs


def all_codes(k=K, p=P):
    return list(product(range(k), repeat=p))


def feedback(secret, guess, p=P):
    """(black, white) pegs. Same semantics as the PDF's get_feedback,
    but uses counts instead of .count() lookups: O(p) not O(p^2)."""
    black = 0
    s_cnt = [0] * 8
    g_cnt = [0] * 8
    for i in range(p):
        if secret[i] == guess[i]:
            black += 1
        else:
            s_cnt[secret[i]] += 1
            g_cnt[guess[i]] += 1
    white = 0
    for c in range(len(s_cnt)):
        if s_cnt[c] and g_cnt[c]:
            white += s_cnt[c] if s_cnt[c] < g_cnt[c] else g_cnt[c]
    return black, white


def build_matrix(codes, p=P):
    """mat[i][j] = feedback score of guess i against secret j, encoded 4*B+W."""
    n = len(codes)
    mat = []
    for g in codes:
        row = bytearray(n)
        for j, s in enumerate(codes):
            b, w = feedback(s, g, p)
            row[j] = 5 * b + w
        mat.append(row)
    return mat


def knuth(codes, mat, first=None, verbose=True, max_guesses=10):
    """Play against every secret -- returns (total guesses, worst case, histogram)."""
    n = len(codes)
    worst = 0
    hist = {}
    total = 0
    worst_secret = None
    # minimax choice is secret-independent for guess 1 -> compute once
    g1 = 0 if first is None else codes.index(first)
    for si, secret in enumerate(codes):
        cand = list(range(n))                     # indices still consistent
        guess = g1
        guesses = 1
        while True:
            fb = mat[guess][si]
            if fb == 4 * P:                       # solved
                break
            cand = [c for c in cand if mat[guess][c] == fb]
            guesses += 1
            if guesses > max_guesses:
                raise RuntimeError("budget blown on %s" % (secret,))
            guess = pick(cand, mat, n)
        total += guesses
        hist[guesses] = hist.get(guesses, 0) + 1
        if guesses > worst:
            worst, worst_secret = guesses, secret
    if verbose:
        print(f"  mean guesses = {total/n:.4f}   worst = {worst}  (secret {worst_secret})")
        print("  histogram:", dict(sorted(hist.items())))
    return total / n, worst, hist


def pick(cand, mat, n, restrict_to_cand=False):
    """Minimax guess. Tie-break: prefer a guess that is itself still possible
    (Knuth's convention when no guess strictly separates), else lowest index."""
    k = len(cand)
    best_key = None
    best_g = cand[0]
    in_cand = set(cand)
    pool = cand if restrict_to_cand else range(n)
    for g in pool:
        row = mat[g]
        buckets = {}
        for c in cand:
            f = row[c]
            buckets[f] = buckets.get(f, 0) + 1
        worst = max(buckets.values())
        key = (worst, -len(buckets), 0 if g in in_cand else 1, g)
        if best_key is None or key < best_key:
            best_key, best_g = key, g
    return best_g


def minimize_worst(cand, mat, n):
    """Return (worst_group_size, guess) for the best guess -- for exercise 2."""
    k = len(cand)
    best = None
    for g in range(n):
        row = mat[g]
        buckets = {}
        for c in cand:
            f = row[c]
            buckets[f] = buckets.get(f, 0) + 1
        worst = max(buckets.values())
        if best is None or worst < best[0]:
            best = (worst, g, len(buckets))
    return best


def score_guess(codes, mat, g):
    """Distribution of outcomes over all 1296 possible secrets for guess g."""
    row = mat[g]
    buckets = {}
    for c in range(len(codes)):
        buckets[row[c]] = buckets.get(row[c], 0) + 1
    return buckets


