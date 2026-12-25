"""Exact set cover benchmark entry (Python, standard library only).

Each run reads the one batch file in /input and writes the matching
/output file: one line per instance, the minimum number of subsets
covering the universe, or -1 when an element belongs to no subset.
Subsets and universes are Python integer bitmasks throughout, so the
hot loops are single big-int operations.

Solver outline: drop empty, duplicate and dominated subsets; drop
redundant elements (covered whenever some other element is); take a
greedy cover as an upper bound; then prove the optimum with an
iterative-deepening branch search on the uncovered element with the
fewest covering subsets, pruned by size and packing lower bounds and
a memo of failed states.  The search only ever has to close the gap
between the greedy bound and the lower bound, which the reductions
usually make small.
"""

import os
import sys

sys.setrecursionlimit(10000)


def undominated(pool):
    """Keep only subsets not contained in any other, largest first."""
    kept = []
    for mask in sorted(pool, key=int.bit_count, reverse=True):
        for other in kept:
            if mask & ~other == 0:
                break
        else:
            kept.append(mask)
    return kept


def redundant_elements(universe_size, masks):
    """Bitmask of elements covered for free whenever another is."""
    cover = [0] * universe_size       # element -> bitmask of subsets
    for index, mask in enumerate(masks):
        rest = mask
        while rest:
            bit = rest & -rest
            cover[bit.bit_length() - 1] |= 1 << index
            rest ^= bit
    redundant = 0
    for a in range(universe_size):
        cover_a = cover[a]
        for b in range(universe_size):
            if b != a and cover[b] & ~cover_a == 0 \
                    and (cover[b] != cover_a or b < a):
                redundant |= 1 << a
                break
    return redundant


def greedy_bound(target, masks):
    """Tightest greedy cover count under three tie-break rules."""
    best = len(masks)
    for mode in range(3):
        uncovered = target
        count = 0
        while uncovered:
            if mode == 0:
                pick = max(masks,
                           key=lambda s: (s & uncovered).bit_count())
            elif mode == 1:
                pick = max(masks, key=lambda s: (
                    (s & uncovered).bit_count(), s.bit_count()))
            else:
                pick = max(masks, key=lambda s:
                           (s & uncovered).bit_count() * 64 - s.bit_count())
            if not pick & uncovered:
                break
            uncovered &= ~pick
            count += 1
        else:
            best = min(best, count)
    return best


def solve_one(universe_size, subsets):
    full = (1 << universe_size) - 1
    masks = []
    seen = set()
    union = 0
    for mask in subsets:
        union |= mask
        if mask and mask not in seen:
            seen.add(mask)
            masks.append(mask)
    if union != full:
        return -1
    if full in seen:
        return 1

    masks = undominated(masks)
    target = full & ~redundant_elements(universe_size, masks)
    if not target:
        return 1
    # Shrinking to the target can create fresh domination.
    masks = undominated({mask & target for mask in masks if mask & target})

    # Covering subsets per element, and each element's neighbourhood
    # (elements sharing a subset with it) for the packing bound.
    by_element = {}
    rest = target
    while rest:
        bit = rest & -rest
        by_element[bit] = []
        rest ^= bit
    for mask in masks:
        rest = mask
        while rest:
            bit = rest & -rest
            by_element[bit].append(mask)
            rest ^= bit
    max_size = max(mask.bit_count() for mask in masks)
    neighbours = {}
    for bit, options in by_element.items():
        near = 0
        for mask in options:
            near |= mask
        neighbours[bit] = near
    packing_order = [(bit, neighbours[bit]) for bit in
                     sorted(neighbours,
                            key=lambda b: neighbours[b].bit_count())]
    # Branch on the uncovered element with fewest covering subsets:
    # option counts are static, so the first uncovered element in
    # this order is that element.
    branch_order = sorted(by_element.items(), key=lambda kv: len(kv[1]))
    failed = {}

    def lower_bound(uncovered):
        # Size bound: even the largest subsets cover max_size each.
        bound = -(-uncovered.bit_count() // max_size)
        # Packing bound: uncovered elements no two of which share a
        # subset each need their own subset.
        rest = uncovered
        packing = 0
        for bit, near in packing_order:
            if rest & bit:
                packing += 1
                rest &= ~near
                if not rest:
                    break
        return max(bound, packing)

    def can_cover(uncovered, k):
        if not uncovered:
            return True
        if k <= 0:
            return False
        if failed.get(uncovered, -1) >= k:
            return False
        size_bound = -(-uncovered.bit_count() // max_size)
        if size_bound > k or (size_bound >= k - 1
                              and lower_bound(uncovered) > k):
            failed[uncovered] = max(k, failed.get(uncovered, -1))
            return False
        chosen_options = None
        for bit, options in branch_order:
            if uncovered & bit:
                chosen_options = options
                break
        ordered = sorted(chosen_options,
                         key=lambda s: (s & uncovered).bit_count(),
                         reverse=True)
        for mask in ordered:
            if can_cover(uncovered & ~mask, k - 1):
                return True
        failed[uncovered] = max(k, failed.get(uncovered, -1))
        return False

    best = greedy_bound(target, masks)
    for k in range(lower_bound(target), best):
        if can_cover(target, k):
            return k
    return best


def parse_batch(data):
    """Yield (universe_size, subset masks) per instance in the batch."""
    if not data:
        return
    total = data[0]
    pos = 1
    for _ in range(total):
        universe_size = data[pos]
        subset_count = data[pos + 1]
        pos += 2
        subsets = []
        for _ in range(subset_count):
            size = data[pos]
            pos += 1
            mask = 0
            for _ in range(size):
                mask |= 1 << data[pos]
                pos += 1
            subsets.append(mask)
        yield universe_size, subsets


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = [n for n in os.listdir(input_dir) if n.endswith(".in")][0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = list(map(int, handle.read().split()))
    answers = [str(solve_one(universe_size, subsets))
               for universe_size, subsets in parse_batch(data)]
    os.makedirs(output_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(output_dir, out_name), "w",
              encoding="utf-8") as handle:
        handle.write("\n".join(answers))
        if answers:
            handle.write("\n")
    print(f"wrote {out_name}: {len(answers)} exact answers")


if __name__ == "__main__":
    main()
