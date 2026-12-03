"""Interactive Mastermind solver -- generalised to k colours and p pegs.

Run it:

    python3 interactive.py

It asks for the number of colours and pegs, then offers two modes:

  [auto]   you type a secret (or press Enter for a random one) and the solver
           plays the whole game against it, showing every step.

  [manual] you are the code-maker. The solver prints a guess, you type the
           feedback, and it narrows down the candidates. This is the mode to
           use if you want it to help you win a real game.

Colours are letters A..Z (or numbers, if you prefer typed input).

Strategy notes (see SOLUTIONS.md):
  * opening guess is a "split colours" guess -- AABB for 4 pegs, AABBC for 5.
    For 6x4 it is one of the 90 provably-optimal openers (worst bucket 256).
  * every later guess minimises the largest surviving feedback bucket.
  * the guess pool is ALL k^p codes, not just the surviving candidates S.
    That is required for Knuth's 5-guess guarantee: restricting to S is faster
    but measurably worse in the worst case (6 instead of 5 on 6x4).

Cost: the full-pool step is O(|S| * k^p * p). Fine for 6x4 (~1 s/turn), hopeless
for 8x5 (~450 s/turn), so large games offer a cheaper candidate-only search.
"""
import random
import re
import sys
import time
from itertools import product

from general import feedback, minimax_guess, split_guess

MAX_CODES_FULL = 2000      # above this, full-pool minimax is too slow to be fun
MAX_CODES_ANY = 40000      # above this, even the restricted search is hopeless
SLOW_STEP = 20_000_000     # comparisons after which we warn before a turn


# ---------------------------------------------------------------- input helpers

def ask_int(prompt, lo, hi):
    while True:
        raw = input(prompt).strip()
        if not raw:
            print("  please enter a number")
            continue
        try:
            v = int(raw)
        except ValueError:
            print(f"  {raw!r} is not an integer")
            continue
        if not (lo <= v <= hi):
            print(f"  must be between {lo} and {hi}")
            continue
        return v


def colour_name(i):
    return chr(65 + i) if i < 26 else f"#{i}"


def names(code):
    return "".join(colour_name(c) for c in code)


def parse_code(raw, k, p):
    """Parse 'AABB', 'aabb', '0 1 1 2', '0,1,1,2' into a tuple, or None.

    With more than 10 colours a bare digit string is ambiguous ('12' = colours
    1,2 or colour 12), so multi-digit colours must be space- or comma-separated.
    """
    tokens = [t for t in raw.replace(",", " ").split() if t]
    if len(tokens) > 1:
        try:
            vals = [int(t) for t in tokens]
        except ValueError:
            return None
        if len(vals) == p and all(0 <= v < k for v in vals):
            return tuple(vals)
        return None

    text = "".join(tokens).upper()
    if len(text) != p:
        return None
    vals = []
    for ch in text:
        if ch.isdigit():
            vals.append(int(ch))
        elif "A" <= ch <= "Z":
            vals.append(ord(ch) - 65)
        else:
            return None
    if all(0 <= v < k for v in vals):
        return tuple(vals)
    return None


def parse_feedback(raw, p):
    """Parse '2 1', '2,1', '2B1W', '2b1w', 'black 2 white 1' into (black, white)."""
    low = raw.lower().replace("black", "b").replace("white", "w")
    nums = re.findall(r"\d+", low)
    if len(nums) != 2:
        return None
    b, w = int(nums[0]), int(nums[1])
    if not (0 <= b <= p and 0 <= w <= p and b + w <= p):
        return None
    return b, w


# ---------------------------------------------------------------- the game

def next_guess(cand, codes, p, restrict_to_cand):
    pool = cand if restrict_to_cand else codes
    work = len(cand) * len(pool) * p
    if work > SLOW_STEP:
        print(f"     [scoring {len(pool)} guesses x {len(cand)} candidates "
              f"≈ {work / 1e6:.0f}M comparisons, this may take a while...]")
    return minimax_guess(cand, p, pool)


def play_auto(secret, k, p, restrict_to_cand):
    codes = list(product(range(k), repeat=p))
    cand = list(codes)
    guess = split_guess(p, k)
    t_start = time.time()
    turn = 0
    while True:
        turn += 1
        b, w = feedback(guess, secret, p)
        print(f"  {turn}. guess {names(guess):<{p}}  ->  {b} black, {w} white"
              f"   ({len(cand)} candidate{'s' if len(cand) != 1 else ''} before)")
        if b == p:
            print(f"\n  solved in {turn} guess{'es' if turn != 1 else ''}"
                  f"  ({time.time() - t_start:.1f}s)")
            return turn
        cand = [s for s in cand if feedback(guess, s, p) == (b, w)]
        if not cand:
            print("\n  !! no candidates left -- impossible feedback (internal bug)")
            return None
        guess = next_guess(cand, codes, p, restrict_to_cand)


def play_manual(k, p, restrict_to_cand):
    """You are the code-maker: the solver guesses, you supply the feedback."""
    codes = list(product(range(k), repeat=p))
    cand = list(codes)
    guess = split_guess(p, k)
    turn = 0
    print("\n  You are the code-maker. After each guess, type the feedback as"
          "\n  '<black> <white>' (e.g. '2 1' or '2B1W'). Ctrl-C to stop.\n")

    while True:
        turn += 1
        if len(cand) == 1:
            only = cand[0]
            print(f"  candidate set has collapsed to one code: {names(only)}")
            print(f"  {turn}. guess {names(only)}  ->  should be "
                  f"{p} black, 0 white")
            return turn

        print(f"  {turn}. guess {names(guess):<{p}}"
              f"   ({len(cand)} candidate{'s' if len(cand) != 1 else ''} before)")
        while True:
            raw = input("     feedback: ").strip()
            fb = parse_feedback(raw, p)
            if fb is None:
                print(f"     need two numbers with black+white <= {p},"
                      " e.g. '2 1'")
                continue
            b, w = fb
            narrowed = [s for s in cand if feedback(guess, s, p) == (b, w)]
            if not narrowed:
                print(f"     no code is consistent with {b}B{w}W for this guess.")
                print("     that feedback cannot happen -- check for a typo"
                      f" (must satisfy black+white <= {p})")
                continue
            break
        left = f"{len(narrowed)} candidate{'s' if len(narrowed) != 1 else ''} left"
        print(f"     -> {b} black, {w} white   ({left})")

        if b == p:
            print(f"\n  solved in {turn} guess{'es' if turn != 1 else ''}")
            return turn
        cand = narrowed
        guess = next_guess(cand, codes, p, restrict_to_cand)


def main():
    print("=" * 62)
    print("  Mastermind solver -- Knuth minimax, generalised")
    print("=" * 62)

    while True:
        k = ask_int("\nNumber of colours: ", 1, 26)
        p = ask_int("Number of pegs   : ", 1, 10)
        n = k ** p
        if n <= MAX_CODES_ANY:
            break
        print(f"\n  {k}^{p} = {n} possible codes -- too many for brute-force"
              f" minimax (limit {MAX_CODES_ANY}).")
        print("  Try fewer colours or fewer pegs.\n")

    shown = ", ".join(colour_name(i) for i in range(min(k, 12)))
    if k > 12:
        shown += ", ..."
    print(f"\n{k} colours ({shown}), {p} pegs, {n} possible codes")

    restrict = False
    if n > MAX_CODES_FULL:
        print(f"\n  {n} codes is a lot for brute-force minimax.")
        print("  Two search modes:")
        print(f"    [1] exact -- scores all {n} guesses per turn "
              f"(~{n * n * p / 1e6:.0f}M comparisons/turn). Keeps Knuth's bound.")
        print("    [2] fast  -- scores only surviving candidates. Much quicker,")
        print("                but can exceed the guaranteed bound.")
        while True:
            mode = input("  Choose [1/2, default 2]: ").strip() or "2"
            if mode in ("1", "2"):
                break
            print("  enter 1 or 2")
        restrict = mode == "2"

    print("\nMode:")
    print("  [1] auto   -- you give a secret, the solver plays it out")
    print("  [2] manual -- you give the feedback, the solver guesses")
    while True:
        mode = input("  Choose [1/2, default 1]: ").strip() or "1"
        if mode in ("1", "2"):
            break
        print("  enter 1 or 2")

    if mode == "2":
        guesses = play_manual(k, p, restrict)
    else:
        example_letters = names(tuple(i % k for i in range(p)))
        example_digits = " ".join(str(i % k) for i in range(p))
        print("\nSecret code -- press Enter for a random one, or type it")
        print(f"(e.g. {example_letters}, or '{example_digits}')")
        hidden = False
        while True:
            raw = input("Secret: ").strip()
            if not raw:
                secret = tuple(random.randrange(k) for _ in range(p))
                print("  (random secret chosen -- hidden until the end)")
                hidden = True
                break
            parsed = parse_code(raw, k, p)
            if parsed is not None:
                secret = parsed
                break
            print(f"  could not read that as {p} pegs over {k} colours"
                  f" ({colour_name(0)}..{colour_name(k - 1)})")
        print()
        if not hidden:
            print(f"  secret: {names(secret)}\n")
        guesses = play_auto(secret, k, p, restrict)
        if hidden:
            print(f"  the secret was {names(secret)}")

    if guesses is not None and guesses > 5:
        print(f"  ({guesses} guesses -- above 5. Knuth's bound is a 6x4 fact;"
              " this game is larger.)")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\naborted")
        sys.exit(1)
