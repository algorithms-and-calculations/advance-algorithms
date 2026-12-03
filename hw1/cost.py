"""Exercise 3/4: measured cost of one minimax step, and a bounded 8x5 demo."""
import time, random
from general import feedback, minimax_guess, play
from itertools import product

random.seed(7)
print("cost of ONE minimax step (full scan: |S| candidates x |pool| guesses x p pegs)")
for k, p in [(4, 4), (6, 4), (8, 4), (5, 5), (6, 5), (8, 5)]:
    n = k ** p
    codes = list(product(range(k), repeat=p))
    # worst realistic case after guess 1: S shrinks to the largest bucket (~1/12 of n)
    cand = codes[:max(1, n // 12)]
    pool = codes
    t0 = time.time()
    minimax_guess(cand, p, pool)
    dt = time.time() - t0
    print(f"  k={k} p={p}: |S|={len(cand):6d} |pool|={n:6d}  -> {dt:8.2f}s "
          f"({len(cand)*len(pool)*p/1e6:8.1f}M peg-comparisons)")

print("\nfull games, 8 colors x 5 pegs = 32768 codes (tiny sample -- this is the point)")
t0 = time.time()
for _ in range(2):
    sec = tuple(random.randrange(8) for _ in range(5))
    path = play(sec, 8, 5)
    print("  secret", sec, "->", len(path), "guesses")
print(f"  wall time {time.time()-t0:.1f}s for 2 games")
