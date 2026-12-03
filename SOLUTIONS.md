# Mastermind — Student Exercises (§6 of `Mastermind_knuth.pdf`)

Solutions worked one exercise at a time. Every number here was produced by
running the accompanying code, not estimated.

Accompanying files:

| file | what it is |
|---|---|
| `mastermind.py` | core: feedback function, 1296×1296 feedback table, candidate filtering |
| `full.py` | exhaustive game tree, memoised on candidate set → exact guess histogram |
| `general.py` | generalised k colours × p pegs, matrix-free, validated inputs |
| `cost.py` | timing of a single minimax step across game shapes |

---

## Exercise 1 — Manual calculation

Secret `[R, B, G, Y]`, guess `[B, R, G, W]`.

The golden rule: **black pegs are settled first, and a position settled as black
is removed from *both* strings before whites are counted.**

### Step 1 — Black pegs

Compare position by position:

| pos | secret | guess | match? |
|---|---|---|---|
| 1 | R | B | no |
| 2 | B | R | no |
| 3 | G | G | **yes** |
| 4 | Y | W | no |

`black = 1`

### Step 2 — Strike out the black position

Position 3 is spent. What is left over:

- secret `[R, B, Y]`
- guess `[B, R, W]`

### Step 3 — White pegs, colour by colour

For each colour, add `min(secret_count, guess_count)`:

| colour | in secret left | in guess left | white |
|---|---|---|---|
| R | 1 | 1 | **1** |
| B | 1 | 1 | **1** |
| G | 0 (spent as black) | 0 | 0 |
| Y | 1 | 0 | 0 |
| W | 0 | 1 | 0 |

`white = 2`

### Answer

**1 Black, 2 White** — matching the handout's §2 example, so this is really a
check that you can reproduce the procedure rather than a new case.

### Why the procedure is in this order

Both steps are about *not paying for the same peg twice*:

- **Skipping Step 2** double-counts. A green that is already scored as black
  would also be scored as white, giving 3 whites instead of 2.
- **Skipping the `min()`** lets duplicates inflate. `RBBB` vs `BBBR` is
  **2B 2W**, not more: the secret holds three B's and the guess holds three B's,
  but only two of each are still available after the black pegs take positions
  2 and 3.

Useful edge cases to sanity-check any implementation with:

| secret | guess | feedback | why it is a trap |
|---|---|---|---|
| `RRBB` | `BBRR` | 0B 4W | no position matches, but all 4 colours do |
| `RRRR` | `BBBB` | 0B 0W | four colour letters on each side, zero overlap |
| `RBBB` | `BBBB` | 3B 0W | `min()` caps whites at the number of unmatched pegs |
| `RBBB` | `BBBR` | 2B 2W | duplicates on both sides; naive counting over-reports |

Both of the handout's own examples were checked this way, as was the `feedback()`
function in `mastermind.py` against a literal transcription of the definition on
20 000 random `(secret, guess)` pairs — zero disagreements.

---

## Exercise 2 — Why `AABB` is a better opener than `AAAA`

### The criterion, stated precisely

Score a guess by **the size of its worst bucket**: pretend the secret is each of
the 1296 codes in turn, sort the 1296 codes into buckets by the feedback that
guess would produce, and look at the largest bucket. Minimax picks the guess
whose largest bucket is smallest. That bucket is the number of codes you could
still be facing after one guess, in the unluckiest case.

### Measured results

| opening | distinct feedbacks | largest bucket | share of 1296 |
|---|---|---|---|
| `AAAA` | 5 | **625** | 48.2 % |
| `ABCD` | 14 | 312 | 24.1 % |
| `AABC` | 14 | 276 | 21.3 % |
| **`AABB`** | **13** | **256** | **19.8 %** |

256 is the minimum over all 1296 possible openings; 90 openings achieve it
(`AABB`, `AACC`, `BBDD`, … plus a few others). So `AABB` is **optimal but not
unique** — which is what the handout means by "or similar split colours".

### Why `AAAA` is limited to 5 outcomes

With one colour in every slot, every A is interchangeable. `AAAA` can therefore
only ever answer "how many A's are in the secret" — 0, 1, 2, 3, or 4 — and
**never reports a white peg at all**. The measured buckets confirm it: the five
outcomes are `0B0W`, `1B0W`, `2B0W`, `3B0W`, `4B0W`, with no white anywhere.

This is a *positional* blindness. "One A, right place" and "one A, wrong place"
are both just "one A" to `AAAA`, so the in-place/out-of-place distinction — the
entire source of information in Mastermind — is thrown away.

The consequence is the 625 bucket: `0B0W` means "no A in the secret", and the
number of codes with no A is exactly `5^4 = 625` (the other five colours). Nearly
half of all secrets land there, and 625 codes are mutually indistinguishable.

### Why `AABB` is not just "more buckets"

`ABCD` produces **more** distinct feedbacks than `AABB` (14 vs 13) yet has a
**worse** worst case (312 vs 256). Its distribution is badly shaped: it dumps
312 codes into its top bucket `0B2W`. So "maximise the number of distinct
answers" is the wrong criterion — it can prefer a guess that resolves finely in
most cases and catastrophically in one. Minimax scores the *worst* case, which is
the thing the 5-guess guarantee is about.

### The subtlety: `AABB`'s "no information" branch is its best branch

`AABB`'s worst-case buckets are three-way tied at 256: `1B0W`, `0B1W`, and
`0B0W`. That last one looks like it learns nothing — "neither A nor B appears" is
a vague statement. But measure what it actually eliminates:

| opening | on `0B0W`, codes left | codes eliminated |
|---|---|---|
| `AAAA` | 625 | 671 |
| `AABB` | **256** | **1040** |

`AABB`'s vaguest branch deletes **1040 of 1296 codes — 80 % of the game — in one
guess**. "Learned nothing exact" is not the same as "eliminated nothing".

Minimax does not score a branch by how precise the learned fact *sounds*; it
scores it by **how many codes remain to be searched**. A coarse fact can be an
enormous fact. `5^4 = 625` versus `4^4 = 256` is the whole story: each colour
that is ruled out entirely deletes a whole dimension of the search space, and
`AABB`'s bad branch rules out **two** colours where `AAAA`'s rules out one.

### Answer

`AABB` is preferred because it minimises the worst-case surviving set (256 vs
625). It achieves this by asking about **two** colours in one guess, which lets
it either confirm or completely eliminate both — halving the worst case — while
`AAAA` can only ever interrogate one colour and cannot distinguish placement at
all. The fact that some `AABB` branch yields a coarse statement is irrelevant;
that branch still removes 80 % of the candidates.

---

## Exercise 3 — Complexity of the minimax step

Let `n = k^p` be the number of possible codes (1296 for 6 colours × 4 pegs),
`m = |S|` the size of the current candidate set, and `p` the number of pegs.

### The loops

Minimax (§3, steps 6–7) is a nested loop:

```
for each guess g in the pool       # n iterations — the pool is ALL codes, not just S
    for each candidate s in S      # m iterations
        compute feedback(g, s)     # O(p): p position comparisons
```

### Cost of one turn

- `n · m` feedback computations
- each costing `O(p)`

so one minimax step is

```
Θ(n · m · p)
```

For 6×4 at the opening turn (`m = n = 1296`) that is `1296 × 1296 × 4 ≈ 6.7 M`
peg comparisons **for a single turn**.

### Cost of the whole game

`S` shrinks monotonically, so with `t` turns and sizes `m₁ > m₂ > … > m_t`:

```
total = Σᵢ n · mᵢ · p  =  n · p · Σᵢ mᵢ
```

The `n` factor — the guess pool — **does not shrink**. This is the practical
problem with the algorithm: even when `S` is down to 3 codes, you still score all
1296 guesses against those 3. Work falls by a factor of ~430 while the state space
falls by 1296.

### Worst case

Setting every `mᵢ = n` (i.e. assuming nothing ever shrinks):

```
t · n² · p
```

Measured comparison:

| | value |
|---|---|
| loose bound, `t = 5`, every `mᵢ = n` | 5 × 1296² × 4 ≈ **33.6 M** |
| realistic game, buckets `1296 → 256 → 18 → 3 → 1` | 1296 × 4 × 1574 ≈ **8.2 M** |

The loose bound is 4.1× pessimistic.

### The practically useful fact: turn 1 dominates

Because `Σmᵢ ≈ m₁ + ε` (the first bucket is by far the largest), the whole game
costs about

```
2 × (cost of turn 1)
```

not `5 ×`. Measured: **turn 1 is 82 % of the total work of a 6×4 game.** So when
optimising, optimise the *opening* step — everything after it is noise. This is
also why the 8×5 benchmark is dominated by its first two turns.

### Why it scales so brutally

`n = k^p` appears **squared** in the bound. Going from 6×4 (`n = 1296`) to
8×5 (`n = 32768`) multiplies `n` by 25, so `n²` grows by ~640× and `p` adds
another 1.25×. Measured cost of one minimax step, pure Python, with `|S|` set to
the largest bucket after turn 1:

| k | p | \|S\| | pool `n` | time | peg comparisons |
|---|---|---|---|---|---|
| 4 | 4 | 21 | 256 | 0.02 s | 0.02 M |
| 6 | 4 | 108 | 1 296 | 0.56 s | 0.6 M |
| 8 | 4 | 341 | 4 096 | 5.8 s | 5.6 M |
| 5 | 5 | 260 | 3 125 | 3.8 s | 4.1 M |
| 6 | 5 | 648 | 7 776 | 23.6 s | 25 M |
| 8 | 5 | 2 730 | 32 768 | **446 s** | 447 M |

The times track `m · n · p` almost exactly (0.6 M comparisons → 0.56 s is
≈ 1 M comparisons/s in pure Python), which is direct confirmation of the
`Θ(n·m·p)` model.

### Two ways to make it practical

1. **Precompute the feedback table.** All `n²` feedbacks can be computed once:
   1296² = 1.68 M pairs, one byte each — 1.7 MB. A turn then becomes a table
   lookup rather than a recompute, removing the `p` factor and most of the
   constant. `mastermind.py` does this, which is why it can enumerate the
   *entire* 1296-secret game tree in 9 s.
2. **Cut the guess pool — carefully.** Scoring only guesses inside `S` is
   tempting (`m²` instead of `m·n`), but it **destroys the 5-guess guarantee**:

   | guess pool | mean | worst case |
   |---|---|---|
   | all 1296 codes | 4.458 | **5** |
   | only codes in `S` | 4.472 | **6** |

   Average cost barely changes; the worst case gets worse. Sometimes the only
   way to split `S` well is a guess you already know is wrong — restricting to
   `S` removes exactly those maximally-splitting probes. Knuth's proof depends on
   the wider pool, which is why the handout's step 6 says "*any* code, not just
   those in S" and why that clause is load-bearing rather than an aside.

---

## Exercise 4 — Adapting the code to k colours and p pegs

`general.py`. The handout's `get_feedback` hardcodes `4` in five places; making it
general is `range(p)`. But **three traps do not get fixed by `range(p)`**, and
each of them is a real bug rather than a style point.

### Trap 1 — the feedback encoding collides

The fast implementation encodes `(black, white)` as a single integer so it can be
used as a dict/array key. The natural choice is

```python
key = 4 * black + white          # WRONG
```

With 4 pegs, `(0 black, 4 white) = 4` and `(1 black, 0 white) = 4` — **the same
number**. This is not hypothetical:

- secret `RBGY`, guess `YGBR` → **0B 4W** (a perfect derangement)
- secret `RBBB`, guess `RGGG` → **1B 0W**

Both encode to 4, so the solver silently treats two different feedbacks as one.
This bug actually appeared while writing this code and produced spurious
worst-case-6 games until it was found.

**Fix: use base `p+1`, not base `p`.**

```python
key = (p + 1) * black + white
```

`white ∈ [0, p]`, so `p+1` digit values are needed; `(p+1)*black + white` is then
injective. For `p = 4` that is base 5. All 15 reachable `(b, w)` pairs with
`b + w ≤ 4` map to 15 distinct integers — verified.

Note the base comes from the **peg count**, not the colour count. Writing
`6*black + white` because there are 6 colours would be correct but arbitrary;
`p+1` is the minimum.

### Trap 2 — what "solved" means

The handout ends the game at `black == 4`. Generalised, that is `black == p`.
It must **not** become `black + white == p`:

- secret `BBRR`, guess `RRBB` → **0B 4W**

`black + white = 4 = p`, but not a single peg is in the right place. Testing the
sum would declare the code broken on an entirely wrong guess. Only `black == p`
means solved. (Same root cause as Trap 1: treating "adds up to p" as "correct".)

### Trap 3 — the table cannot be precomputed

| game | codes `k^p` | table `(k^p)²` entries | memory @ 1 byte |
|---|---|---|---|
| 6 × 4 | 1 296 | 1 679 616 | 1.6 MiB |
| 8 × 5 | 32 768 | 1 073 741 824 | **1 GiB** |
| 8 × 5, as a Python list of ints | | | ~8 GiB |

`8^10 = 2^30` exactly, so the 8×5 table is 1 GiB *optimistically* — and a Python
list of ints is ~8 GiB because each entry is a pointer plus an int object. The
naive port does not merely get slow, it gets OOM-killed.

**Fix: treat the table as an optimisation, not part of the algorithm.** Compute
`feedback()` on demand inside the loop. Memory becomes `O(k^p)` (just the code
list), and the cost is the same `Θ(n·m·p)` already derived — the `p` factor is
paid in time instead of in RAM.

The middle ground worth knowing: compute the row for the *current* guess only
(`n` feedbacks per guess) instead of the whole square. Memory `O(n)`, and no
square is ever materialised. Not used here, because the homework asks for an
adaptation rather than an optimisation.

### Trap 4 (bonus) — the opening guess must be generated, not hardcoded

`AABB` is a 4-peg guess. The 5-peg analogue is `AABBC` — every colour tested
twice where possible, which is what makes the worst bucket small (Exercise 2).
Passing the 4-peg `AABB` into a 5-peg game is an `IndexError`; `general.py`
raises an explicit `ValueError` instead:

```
4-peg guess into a 5-peg game -> ValueError: first guess (0, 1, 2, 3) has 4 pegs, game uses 5
```

### Measured results

Full minimax pool (all `k^p` codes eligible, per §3 step 6), sample of random
secrets:

| k | p | opening | guesses per secret | worst | wall time |
|---|---|---|---|---|---|
| 6 | 4 | `AABB` | 5,4,5,4,4,4,5,4,4,5 | 5 | 10.4 s |
| 5 | 5 | `AABBC` | 5,4,3 | 5 | 15.9 s |
| 8 | 4 | `AABB` | 5,6 | 6 | 44.4 s |
| 8 | 5 | `AABBC` | 5 (one full game) | — | 70 s |

### The headline conclusion

**Knuth's "at most 5 guesses" is a fact about 6 colours × 4 pegs, not a law.**
8 colours × 4 pegs already needs 6 in the sample above. The guarantee is a
property of the (k, p) game, and it follows from the same `n = k^p` blow-up that
drives the complexity: more codes means finer minimax distinctions are needed
and fewer of them are available per guess.

The exhaustive 6×4 result deserves stating explicitly, since it is the strongest
form of the claim — over **all 1296 secrets** with the full pool. Two tie-break
policies, both giving the same worst case:

| guesses | secrets (`distinct`) | share | secrets (`index`) |
|---|---|---|---|
| 1 | 1 | 0.08 % | 1 |
| 2 | 6 | 0.46 % | 6 |
| 3 | 62 | 4.78 % | 62 |
| 4 | 557 | 42.98 % | 533 |
| 5 | 670 | 51.70 % | 694 |
| **mean** | **4.4576** | | **4.4761** |
| **worst** | **5** | | **5** |

Both confirm Knuth's bound. The `distinct` mean of 4.458 beats his published
4.478; `index` (prefer the lowest-index tied guess) gives 4.476 and also beats
it. Neither is "the" answer — the bound is the theorem, the average is a
tie-break artefact. Reproduce with `python3 full.py`.

Note the interesting bit: the richest tie-break (`distinct`) is better on average
but **identical** on the worst case. That is minimax in a nutshell — the
worst-case bound is set by the primary criterion (smallest worst bucket), and
everything else is only a second-order tie-break that cannot move it.

---

## Errata in the handout

1. **The §4 Python snippet is truncated in the PDF.** Two lines are cut off
   mid-token — `if secret[i] != gue` and `guess_unmatched.cou`. The logic is
   correct; the typesetting clipped the lines. Full version:

   ```python
   def get_feedback(secret, guess):
       black = sum(1 for i in range(4) if secret[i] == guess[i])
       secret_unmatched = [secret[i] for i in range(4) if secret[i] != guess[i]]
       guess_unmatched  = [guess[i]  for i in range(4) if secret[i] != guess[i]]
       white = 0
       for color in set(guess_unmatched):
           white += min(secret_unmatched.count(color), guess_unmatched.count(color))
       return black, white
   ```

   Verified correct against the §2 definition on 20 000 random pairs. It is
   `O(p²)` though, because `.count()` runs inside the loop; the counting version
   in `mastermind.py` is `O(p)`.

2. **§3 step 6 is load-bearing, not an aside.** "any code, not just those in S"
   is what preserves the 5-guess guarantee. Restricting to `S` is cheaper and
   looks safer, but the measured worst case degrades from 5 to 6 (Exercise 3).




