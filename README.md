# Exact Set Cover Benchmark (Python)

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-blue)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![Python 3.13](https://img.shields.io/badge/python-3.13-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Entry for the make.fun bounty
[u-luna-dev-exact-set-cover-benchmark-python-1efc1918](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918):
exact minimum set cover for a batch of instances, least CPU time wins.

## How it runs

`main.py` (Python 3.13, standard library only) reads the single
`/input/<id>.in` file (or `MAKEFUN_INPUT_DIR`) and writes
`/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`). With no input directory it
falls back to stdin/stdout, so the brief's sample works locally:

```bash
python3 main.py < sample_in.txt
# 2
# -1
```

## Method

All subsets are Python `int` bitmasks over the universe.

1. Dedupe subsets, drop empty and dominated subsets (a subset of another
   subset is never needed), detect impossible instances by union.
2. Relabel elements by degree ascending, so low bits are the best
   packing picks and the cheapest branch elements.
3. Lower bound: subset-size prefix bound and a packing bound (elements
   pairwise sharing no subset each need a distinct subset).
4. Greedy cover as upper bound; if it meets the lower bound, done.
5. Otherwise a decision DFS — "can `r` subsets cover?" — from the upper
   bound down. It branches on the uncovered element with the fewest
   covering subsets (found via per-chunk tables), tries candidates by
   descending gain, drops locally dominated candidates, and prunes with
   the packing bound, the size-prefix bound, and a failed-state memo.

Exact answers only; deterministic output.
