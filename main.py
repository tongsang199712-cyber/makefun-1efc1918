"""Exact set cover benchmark entry (Python, standard library only).

Each run reads the one batch file in /input and writes the matching
/output file: one line per instance, the minimum number of subsets
covering the universe, or -1 when an element belongs to no subset.

Solver outline: drop empty, duplicate and dominated subsets; drop
redundant elements (covered whenever some other element is); take a
greedy cover as an upper bound; then prove the optimum with an
iterative-deepening branch search on the uncovered element with the
fewest covering subsets, pruned by size and packing lower bounds and
a memo of failed states.
"""

import os
import sys

sys.setrecursionlimit(10000)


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

    def undominated(pool):
        pool = sorted(pool, key=int.bit_count, reverse=True)
        kept = []
        for mask in pool:
            for other in kept:
                if mask & ~other == 0:
                    break
            else:
                kept.append(mask)
        return kept

    masks = undominated(masks)

    cover = [0] * universe_size
    for i, mask in enumerate(masks):
        m = mask
        while m:
            bit = m & -m
            cover[bit.bit_length() - 1] |= 1 << i
            m ^= bit
    redundant = 0
    for a in range(universe_size):
        ca = cover[a]
        for b in range(universe_size):
            if b != a and cover[b] & ~ca == 0 and (cover[b] != ca or b < a):
                redundant |= 1 << a
                break
    target = full & ~redundant
    if not target:
        return 1
    masks = undominated({mask & target for mask in masks if mask & target})

    by_element = {}
    m = target
    while m:
        bit = m & -m
        by_element[bit] = []
        m ^= bit
    for mask in masks:
        mm = mask
        while mm:
            bit = mm & -mm
            by_element[bit].append(mask)
            mm ^= bit
    max_size = max(mask.bit_count() for mask in masks)

    # Greedy upper bound under three deterministic tie-break rules;
    # the tightest one caps the exact search below.
    best = len(masks)
    for mode in range(3):
        uncovered = target
        count = 0
        while uncovered:
            if mode == 0:
                pick = max(masks, key=lambda s: (s & uncovered).bit_count())
            elif mode == 1:
                pick = max(
                    masks,
                    key=lambda s: ((s & uncovered).bit_count(), s.bit_count()),
                )
            else:
                pick = max(
                    masks,
                    key=lambda s: (s & uncovered).bit_count() * 64 - s.bit_count(),
                )
            if not pick & uncovered:
                break
            uncovered &= ~pick
            count += 1
        else:
            if count < best:
                best = count

    neighbours = {}
    for bit, options in by_element.items():
        near = 0
        for mask in options:
            near |= mask
        neighbours[bit] = near
    packing_order = [
        (bit, neighbours[bit])
        for bit in sorted(neighbours, key=lambda b: neighbours[b].bit_count())
    ]
    branch_order = sorted(by_element.items(), key=lambda kv: len(kv[1]))
    failed = {}

    def lower_bound(uncovered):
        bound = -(-uncovered.bit_count() // max_size)
        rest = uncovered
        packing = 0
        for bit, near in packing_order:
            if rest & bit:
                packing += 1
                rest &= ~near
                if not rest:
                    break
        return bound if bound > packing else packing

    def can_cover(uncovered, k):
        if not uncovered:
            return True
        if k <= 0:
            return False
        seen_fail = failed.get(uncovered, -1)
        if seen_fail >= k:
            return False
        size_bound = -(-uncovered.bit_count() // max_size)
        if size_bound > k or (size_bound >= k - 1 and lower_bound(uncovered) > k):
            if k > seen_fail:
                failed[uncovered] = k
            return False
        chosen_options = None
        for bit, options in branch_order:
            if uncovered & bit:
                chosen_options = options
                break
        ordered = sorted(
            chosen_options,
            key=lambda s: (s & uncovered).bit_count(),
            reverse=True,
        )
        for mask in ordered:
            if can_cover(uncovered & ~mask, k - 1):
                return True
        if k > failed.get(uncovered, -1):
            failed[uncovered] = k
        return False

    low = lower_bound(target)
    for k in range(low, best):
        if can_cover(target, k):
            return k
    return best


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [n for n in os.listdir(input_dir) if n.endswith(".in")]
    name = names[0]
    with open(os.path.join(input_dir, name), "rb") as fh:
        data = list(map(int, fh.read().split()))
    pos = 0
    answers = []
    if data:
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
            answers.append(str(solve_one(universe_size, subsets)))
    os.makedirs(output_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(output_dir, out_name), "w", encoding="utf-8") as fh:
        fh.write("\n".join(answers))
        if answers:
            fh.write("\n")


if __name__ == "__main__":
    main()
