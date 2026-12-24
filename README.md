# Exact Set Cover Benchmark (Python)

[![make.fun · u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/tongsang199712-cyber/makefun-1efc1918/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/leaderboard)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/tongsang199712-cyber/makefun-1efc1918/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Entry for the make.fun bounty
[u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918).

`main.py` (Python 3.13, standard library only) reads the batch in
`/input/<id>.in` and writes `/output/<id>.out`: one line per instance,
the exact minimum number of subsets covering the universe, or -1 when
some element is in no subset.

Solver outline: drop empty, duplicate and dominated subsets; drop
redundant elements; take a greedy cover as an upper bound; then prove
the optimum with an iterative-deepening branch search on the
uncovered element with the fewest covering subsets, pruned by size
and packing lower bounds and a memo of failed states. All four public
examples pass (ex1-brief, ex2-edges, p1-practice, p2-large), the
slowest in about 0.5 s locally, and 200 random small instances match
brute force.
