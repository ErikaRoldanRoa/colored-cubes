#!/usr/bin/env python3
"""The same puzzle in other dimensions: first counts.

A cube of dimension d has 2d facets. Take 2d colors and give one to each facet; two painted
cubes are the same when a rotation turns one into the other. For d = 3 these are the 30 MacMahon
cubes. Fix one painted cube T, the target. The target puzzle asks to fill the 2^d corners of a
larger copy of T with 2^d different painted cubes; facets that touch inside need not match.

What is computed, and how:
  1. the number of painted cubes, and how many corners of T each of them can fill (d = 2, 3, 4):
     every rotation of every painted cube is compared with every corner of T;
  2. the rule with cycles (d = 2 to 6): the painted cubes that can fill a given corner of T
     correspond to the orders of the d opposite colors, that is, to permutations. Such a cube can
     also fill the corner of T where some of the d colors are replaced by their opposites exactly
     when these colors form whole cycles of the permutation, with an even number of cycles of even
     length. So a permutation with c cycles gives a cube that can fill 2^c corners if all its cycles
     have odd length, and 2^(c-1) corners otherwise. For every permutation, the corners are found
     directly and compared with the rule, and for d = 2, 3, 4 also with the cube turned as in 1;
  3. the stricter puzzle, in which facets that touch inside must have the same color (d = 2, 3, 4):
     all arrangements are listed, then those with 2^d different cubes, then the collections;
  4. the smallest number of squares that can build all six squares (d = 2): every set of 4, 5 and 6
     squares is tried (fewer cannot fill four corners);
  5. two collections of sixteen cubes of dimension 4 with many solutions, one without the target
     and one with it: their solutions are counted. They were found by a random search, so nothing
     here proves that they are the largest;
  6. a set of 24 cubes of dimension 4 that can build all 210 cubes: for every target, each of its
     sixteen corners gets its own cube of the set that can fill it, and without any one of the 24
     cubes some target cannot be built. The set was found by the random search of --sets, with
     4 36984 11, so nothing here proves that fewer cubes cannot do it.

A painted cube is written as 2d numbers: colors 1 and 2 of the target are on its two facets of the
first direction, 3 and 4 on those of the second, and so on.

    python3 higher_dimensions.py                    counts 1 to 6 (about a second, standard library only)
    python3 higher_dimensions.py --search RUNS SEED the random search of 5 (about ten seconds for each run)
    python3 higher_dimensions.py --sets D ROUNDS SEED the random search of 6 in dimension D (4 36984 11: four minutes)
"""
import itertools
import math
import random
import sys
from collections import Counter


def corners(d):
    """The corners of a cube: which of its two facets it lies on, in each direction."""
    return list(itertools.product((0, 1), repeat=d))


def sign(p):
    return (-1) ** sum(p[i] > p[j] for i in range(len(p)) for j in range(i + 1, len(p)))


def rotations(d):
    """Direction i goes to direction p[i], turned over when f[i] = 1; the orientation is kept."""
    return [(p, f) for p in itertools.permutations(range(d)) for f in corners(d)
            if sign(p) * (-1) ** sum(f) == 1]


def turn(cube, rotation):
    p, f = rotation
    new = [0] * len(cube)
    for i in range(len(p)):
        for side in (0, 1):
            new[2 * p[i] + (side ^ f[i])] = cube[2 * i + side]
    return tuple(new)


def painted_cubes(d):
    """One coloring for each painted cube, and the painted cube of each coloring."""
    name, rots = {}, rotations(d)
    for coloring in itertools.permutations(range(1, 2 * d + 1)):
        if coloring not in name:
            for r in rots:
                name[turn(coloring, r)] = coloring
    return sorted(set(name.values())), name


def fits(cube, target, rots):
    """The corners of the target that the cube can fill."""
    d = len(target) // 2
    turned = [turn(cube, r) for r in rots]
    return [k for k, v in enumerate(corners(d))
            if any(all(t[2 * i + v[i]] == target[2 * i + v[i]] for i in range(d)) for t in turned)]


def cycles(p):
    seen, found = set(), []
    for i in range(len(p)):
        c = []
        while i not in seen:
            seen.add(i)
            c.append(i)
            i = p[i]
        if c:
            found.append(c)
    return found


def corners_by_rule(p):
    """Rule 2: the corners where whole cycles are replaced, an even number of them of even length."""
    c, found = cycles(p), set()
    for chosen in itertools.product((0, 1), repeat=len(c)):
        if sum(1 for x, y in zip(c, chosen) if y and len(x) % 2 == 0) % 2 == 0:
            found.add(tuple(int(any(y and i in x for x, y in zip(c, chosen))) for i in range(len(p))))
    return found


def corners_found(p):
    """The same corners, found directly. The target has colors 2i and 2i+1 in direction i. The cube
    has the colors 2i of one corner of the target, and opposite to 2i the color 2p[i]+1."""
    d, found = len(p), set()
    opposite = {2 * i: 2 * p[i] + 1 for i in range(d)}
    opposite.update({b: a for a, b in opposite.items()})
    for v in corners(d):
        here = [2 * i + v[i] for i in range(d)]                  # the target's colors at this corner
        if any(opposite[a] in here for a in here):
            continue                                             # two of them are opposite on the cube
        # turn the cube so that its direction i, with colors 2i and 2p[i]+1, lies where the target
        # wants the one of the two colors that it needs at this corner
        goes, flips = [], 0
        for i in range(d):
            a = 2 * i if 2 * i in here else 2 * p[i] + 1
            goes.append(a // 2)
            flips += (a != 2 * i) ^ v[a // 2]
        if sign(goes) * (-1) ** flips == 1:
            found.add(v)
    return found


def strict_arrangements(d):
    """Arrangements in which the facets that touch inside match. On direction i, the inner color of
    the cube at corner v is the color of the target opposite to the one at v in direction s(v)[i].
    It is the same for the two cubes that touch there, so it does not depend on v[i]."""
    V, inner = corners(d), [{} for _ in range(d)]
    cut = [[v[:i] + v[i + 1:] for i in range(d)] for v in V]

    def place(k, chosen):
        if k == len(V):
            yield list(chosen)
            return
        for s in itertools.permutations(range(d)):
            # s[i] = i would put two different colors on the two facets that touch
            if any(s[i] == i or inner[i].get(cut[k][i], s[i]) != s[i] for i in range(d)):
                continue
            new = [i for i in range(d) if cut[k][i] not in inner[i]]
            for i in new:
                inner[i][cut[k][i]] = s[i]
            yield from place(k + 1, chosen + [s])
            for i in new:
                del inner[i][cut[k][i]]

    target = range(1, 2 * d + 1)
    for chosen in place(0, []):
        cubes = []
        for v, s in zip(V, chosen):
            c = [0] * (2 * d)
            for i in range(d):
                c[2 * i + v[i]] = target[2 * i + v[i]]
                c[2 * i + 1 - v[i]] = target[2 * s[i] + 1 - v[s[i]]]
            cubes.append(tuple(c))
        yield cubes


def filled_sets(masks):
    """Place the cubes one after the other, each in a free corner that it can fill: for every set of
    corners, the number of ways in which the cubes fill exactly that set."""
    ways = {0: 1}
    for m in masks:
        new = Counter()
        for used, w in ways.items():
            free = m & ~used
            while free:
                c = free & -free
                new[used | c] += w
                free ^= c
        ways = new
    return ways


def placements(masks, size):
    """In how many ways do the cubes fill all the corners?"""
    return filled_sets(masks).get((1 << size) - 1, 0)


def can_build(masks, size):
    """Can every corner get its own cube? masks[j]: the corners that cube j can fill. A corner that
    finds no free cube takes one whose corner can move on to another cube (augmenting paths)."""
    holder = {}

    def place(v, seen):
        for j, m in enumerate(masks):
            if m >> v & 1 and j not in seen:
                seen.add(j)
                if j not in holder or place(holder[j], seen):
                    holder[j] = v
                    return True
        return False

    return all(place(v, set()) for v in range(size))


def every_target_masks(d):
    """For every target t and every cube c: the corners of t that c can fill, as a bit mask. They come
    from the corners of the target 1 2 ... 2d by renaming the colors, so that t becomes that target."""
    cubes, name = painted_cubes(d)
    rots, standard = rotations(d), tuple(range(1, 2 * d + 1))
    index = {c: k for k, c in enumerate(cubes)}
    base = [sum(1 << v for v in fits(c, standard, rots)) for c in cubes]
    masks = []
    for t in cubes:
        rename = {t[i]: i + 1 for i in range(2 * d)}
        masks.append([base[index[name[tuple(rename[x] for x in c)]]] for c in cubes])
    return cubes, masks


class Builder:
    """A set of cubes, and for every target a choice of a different cube of the set for each corner
    (a matching), kept up to date when a cube is taken out (augmenting paths)."""

    def __init__(self, masks, n, chosen):
        self.can = [[[c for c in range(len(m)) if m[c] >> v & 1] for v in range(n)] for m in masks]
        self.inside = [False] * len(masks[0])
        for c in chosen:
            self.inside[c] = True
        self.at = [{} for _ in masks]        # for each target: corner -> cube
        self.of = [{} for _ in masks]        # for each target: cube -> corner
        self.builds_all = True
        for t in range(len(masks)):
            for v in range(n):
                if not self.augment(t, v, set()):
                    self.builds_all = False

    def augment(self, t, v, seen):
        for c in self.can[t][v]:
            if self.inside[c] and c not in seen:
                seen.add(c)
                w = self.of[t].get(c)
                if w is None or self.augment(t, w, seen):
                    self.at[t][v] = c
                    self.of[t][c] = v
                    return True
        return False

    def remove(self, c):
        """Take c out if every target can still be built; otherwise leave everything as it was."""
        saved = [(t, dict(self.at[t]), dict(self.of[t])) for t in range(len(self.at)) if c in self.of[t]]
        self.inside[c] = False
        for t, _, _ in saved:
            v = self.of[t].pop(c)
            del self.at[t][v]
            if not self.augment(t, v, set()):
                for t2, a, o in saved:
                    self.at[t2], self.of[t2] = a, o
                self.inside[c] = True
                return False
        return True

    def members(self):
        return [c for c, x in enumerate(self.inside) if x]


def search_sets(d, rounds, seed):
    """Random search for a small set from which every target can be built: start from all the cubes
    and take them out one by one in a random order, each time only if every target can still be
    built; then, round after round, put back one to four cubes from outside and take cubes out again
    in a random order, going back when the set grew."""
    cubes, masks = every_target_masks(d)
    rng, n = random.Random(seed), 2 ** d
    state = Builder(masks, n, range(len(cubes)))
    check(state.builds_all, "all the cubes build every target")
    order = list(range(len(cubes)))
    rng.shuffle(order)
    for c in order:
        state.remove(c)
    best = state.members()
    for r in range(1, rounds + 1):
        now = state.members()
        outside = [c for c in range(len(cubes)) if not state.inside[c]]
        for c in rng.sample(outside, min(len(outside), rng.randint(1, 4))):
            state.inside[c] = True
        trial = state.members()
        rng.shuffle(trial)
        for c in trial:
            state.remove(c)
        if len(state.members()) > len(now):           # worse: go back
            state = Builder(masks, n, now)
            check(state.builds_all, "the set of the round before builds every target")
        if len(state.members()) < len(best):
            best = state.members()
            print(f"   round {r}: {len(best)} cubes", flush=True)
    check(Builder(masks, n, best).builds_all, "the set found builds every target")   # again, from scratch
    return cubes, best


def search(mask, with_target, rng, steps=1500):
    """Random search for a collection with many solutions: again and again, take one cube out and
    choose its replacement, the more solutions the likelier, and more and more strictly so."""
    n = 16
    pool = [k for k, m in enumerate(mask) if m and (with_target or m != (1 << n) - 1)]
    chosen = rng.sample(pool, n)
    for step in range(steps):
        i = rng.randrange(n)
        rest = chosen[:i] + chosen[i + 1:]
        ways = filled_sets([mask[k] for k in rest])
        p = [ways.get(((1 << n) - 1) ^ (1 << c), 0) for c in range(n)]     # every corner but c is filled
        options = [k for k in pool if k not in rest]
        counts = [sum(p[c] for c in range(n) if mask[k] >> c & 1) for k in options]
        best = max(counts)
        if best == 0:
            chosen[i] = rng.choice(options)
            continue
        t = max(0.02, 1.2 * 0.995 ** step)
        weights = [math.exp(math.log(x / best) / t) if x else 0 for x in counts]
        j = rng.choices(range(len(options)), weights)[0]
        chosen[i] = options[j]
    return placements([mask[k] for k in chosen], n), chosen


WITHOUT_TARGET = """13254687 13264578 13274856 13284765 14253678 14263587 14273865 14283756
                    15234687 15243678 16234578 16243587 17234856 17243865 18234765 18243756"""
WITH_TARGET = """12345678 12354867 13254687 13264578 14253678 14263587 15234687 15243678
                 15273468 15283476 16234578 16243587 16273485 16283457 17253468 18263457"""
EVERY_TARGET = """12345876 12354678 13245678 13274658 13274856 14263578 14263857 14273856
                  14283657 15234687 15263847 15283467 15283476 16234758 16234875 16243785
                  16253748 16253874 17243568 17243586 17253468 18234675 18263754 18273645"""


def main():
    data = {}
    print("1. Painted cubes of dimension d, and how many corners of a target they can fill")
    for d in (2, 3, 4):
        cubes, name = painted_cubes(d)
        target, rots = tuple(range(1, 2 * d + 1)), rotations(d)
        data[d] = cubes, name, target, rots, [fits(c, target, rots) for c in cubes]
        check(len(cubes) == math.factorial(2 * d) // (2 ** (d - 1) * math.factorial(d)), "number of cubes")
        n = Counter(len(f) for c, f in zip(cubes, data[d][4]) if c != name[target])
        print(f"   d = {d}: {len(cubes)} painted cubes; besides the target, "
              + ", ".join(f"{n[k]} can fill {k if k else 'none'}" for k in sorted(n)))

    print("2. The rule with cycles, for every order of the opposite colors (a permutation)")
    for d in range(2, 7):
        for p in itertools.permutations(range(d)):
            c, found = cycles(p), corners_found(p)
            count = 2 ** len(c) if all(len(x) % 2 for x in c) else 2 ** (len(c) - 1)
            check(found == corners_by_rule(p) and len(found) == count, f"the rule for {p}")
            if d in data:
                _, _, target, rots, _ = data[d]
                cube = [x for i in range(d) for x in (target[2 * i], target[2 * p[i] + 1])]
                turned = {corners(d)[k] for k in fits(cube, target, rots)}
                check(found == turned, f"the cube of {p}, turned in every way")
        print(f"   d = {d}: {math.factorial(d)} permutations, all as the rule says")

    print("3. The stricter puzzle: facets that touch inside have the same color")
    for d in (2, 3, 4):
        name, every, good = data[d][1], 0, []
        for cubes in strict_arrangements(d):
            every += 1
            kinds = frozenset(name[c] for c in cubes)
            if len(kinds) == 2 ** d:
                good.append(kinds)
        ways = sorted(set(Counter(good).values()))
        check(len(ways) == 1, "every collection has the same number of ways")
        print(f"   d = {d}: {every} arrangement{'s' * (every > 1)}, {len(good)} with {2 ** d} different cubes, "
              f"from {len(set(good))} collection{'s' * (len(set(good)) > 1)}, each in {ways[0]} way{'s' * (ways[0] > 1)}")

    print("4. Sets of squares that can build all six squares")
    cubes, name, target, rots, _ = data[2]
    mask = {t: [sum(1 << k for k in fits(c, t, rots)) for c in cubes] for t in cubes}
    for size in (4, 5, 6):
        n = sum(all(any(placements([mask[t][k] for k in w], 4) for w in itertools.combinations(s, 4))
                    for t in cubes) for s in itertools.combinations(range(6), size))
        print(f"   {size} squares: {n} of the {math.comb(6, size)} sets")

    print("5. Two collections of sixteen cubes of dimension 4")
    cubes, name, target, rots, filled = data[4]
    for text, word in ((WITHOUT_TARGET, "without"), (WITH_TARGET, "with")):
        w = [name[tuple(map(int, c))] for c in text.split()]
        check(len(set(w)) == 16 and (name[target] in w) == (word == "with"), "sixteen different cubes")
        masks = [sum(1 << k for k in filled[cubes.index(c)]) for c in w]
        print(f"   {word} the target: {placements(masks, 16):,} solutions")

    print("6. A set of 24 cubes of dimension 4 that can build all 210 cubes")
    chosen = [name[tuple(map(int, c))] for c in EVERY_TARGET.split()]
    check(len(set(chosen)) == 24, "twenty-four different cubes")
    V = corners(4)
    # the colors that each cube, turned in every way, shows at each corner
    shows = [{(v, tuple(t[2 * i + v[i]] for i in range(4))) for t in (turn(c, r) for r in rots) for v in V}
             for c in chosen]
    masks = {t: [sum(1 << k for k, v in enumerate(V) if (v, tuple(t[2 * i + v[i]] for i in range(4))) in s)
                 for s in shows] for t in cubes}
    check(masks[target] == [sum(1 << k for k in filled[cubes.index(c)]) for c in chosen], "the corners of 1")
    check(all(can_build(m, 16) for m in masks.values()), "every target can be built")
    needed = [any(not can_build(m[:j] + m[j + 1:], 16) for m in masks.values()) for j in range(24)]
    check(all(needed), "every cube of the set is needed")
    print(f"   all {len(masks)} targets can be built; without any one of the 24 cubes, some target cannot")


def check(ok, what):
    if not ok:
        sys.exit(f"CHECK FAILED: {what}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--search"]:
        runs, seed = int(sys.argv[2]), int(sys.argv[3])
        cubes, name = painted_cubes(4)
        target, rots = tuple(range(1, 9)), rotations(4)
        mask = [sum(1 << k for k in fits(c, target, rots)) for c in cubes]
        for with_target in (False, True):
            rng, found = random.Random(seed), []
            for _ in range(runs):
                value, chosen = search(mask, with_target, rng)
                found.append((value, " ".join("".join(map(str, cubes[k])) for k in sorted(chosen))))
            print("with" if with_target else "without", "the target:", sorted((v for v, _ in found), reverse=True))
            print("   ", max(found)[1])
    elif sys.argv[1:2] == ["--sets"]:
        d, rounds, seed = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
        cubes, best = search_sets(d, rounds, seed)
        names = ["".join(map(str, cubes[k])) for k in best]
        print(f"d = {d}, seed {seed}, {rounds} rounds: a set of {len(best)} of the {len(cubes)} cubes builds every target:")
        print("   ", " ".join(names))
        if d == 4:
            print("    this is the set of count 6" if names == EVERY_TARGET.split() else "    another set than that of count 6")
    else:
        main()
