"""Exact minimum set cover for a batch of instances, as fast as possible.

Method: dedupe and drop dominated subsets, relabel elements by degree,
lower bound from subset sizes and a packing bound, greedy upper bound,
then a decision DFS (can r subsets cover?) from the upper bound down.
The DFS branches on the uncovered element with the fewest covering
subsets, prunes with the packing bound and a failed-state memo, and
drops locally dominated candidates. All sets are Python int bitmasks.
"""
import os
import sys


def solve_instance(masks_in, U):
    full = (1 << U) - 1
    seen = set()
    masks = []
    union = 0
    for m in masks_in:
        if m and m not in seen:
            seen.add(m)
            masks.append(m)
            union |= m
    if union != full:
        return -1
    if full in seen:
        return 1
    masks.sort(key=int.bit_count, reverse=True)
    # drop dominated subsets (a subset of another subset is never needed)
    keep = []
    for m in masks:
        for k in keep:
            if m | k == k:
                break
        else:
            keep.append(m)
    masks = keep
    elem_sets = [[] for _ in range(U)]
    for i, m in enumerate(masks):
        mm = m
        while mm:
            b = mm & -mm
            elem_sets[b.bit_length() - 1].append(i)
            mm ^= b
    # relabel elements by degree ascending: low bits are the best
    # packing picks and the cheapest branch elements
    order = sorted(range(U), key=lambda e: len(elem_sets[e]))
    remap = [0] * U
    for new, old in enumerate(order):
        remap[old] = new
    new_masks = []
    for m in masks:
        r = 0
        while m:
            b = m & -m
            r |= 1 << remap[b.bit_length() - 1]
            m ^= b
        new_masks.append(r)
    masks = new_masks
    elem_sets = [elem_sets[old] for old in order]
    # conflict[e]: every element sharing a subset with e (packing bound)
    conflict = [0] * U
    for e in range(U):
        c = 0
        for i in elem_sets[e]:
            c |= masks[i]
        conflict[e] = c
    elem_cands = [[masks[i] for i in elem_sets[e]] for e in range(U)]
    degrees = [len(c) for c in elem_cands]
    pref = [0]
    for m in masks:
        pref.append(pref[-1] + m.bit_count())
    # branch tables: per 8-bit chunk, the min-degree element in the chunk
    tables = []
    for c in range(5):
        tab = [-1] * 256
        for x in range(1, 256):
            b = x & -x
            j = c * 8 + (b.bit_length() - 1)
            prev = tab[x ^ b]
            if j >= U:
                tab[x] = prev
            elif prev < 0 or degrees[j] < degrees[prev]:
                tab[x] = j
            else:
                tab[x] = prev
        tables.append(tab)
    t0, t1, t2, t3, t4 = tables
    # lower bound: subset sizes, then packing
    lb = 0
    while pref[lb] < U:
        lb += 1
    rem = full
    pack = 0
    while rem:
        b = rem & -rem
        pack += 1
        rem &= ~conflict[b.bit_length() - 1]
    if pack > lb:
        lb = pack
    # greedy upper bound
    unc = full
    ub = 0
    while unc:
        best = 0
        bg = 0
        for m in masks:
            g = (m & unc).bit_count()
            if g > bg:
                bg = g
                best = m
        unc &= ~best
        ub += 1
    if ub == lb:
        return ub
    failed = {}

    def dfs(uncovered, r, masks=masks, conflict=conflict,
            elem_cands=elem_cands, degrees=degrees, pref=pref,
            failed=failed, t0=t0, t1=t1, t2=t2, t3=t3, t4=t4):
        if not uncovered:
            return True
        if r == 0:
            return False
        if uncovered.bit_count() > pref[r]:
            return False
        if r == 1:
            for m in masks:
                if m & uncovered == uncovered:
                    return True
            return False
        prev = failed.get(uncovered)
        if prev is not None and prev >= r:
            return False
        # packing bound: elements pairwise sharing no subset
        rem = uncovered
        pack = 0
        while rem:
            b = rem & -rem
            pack += 1
            if pack > r:
                failed[uncovered] = r
                return False
            rem &= ~conflict[b.bit_length() - 1]
        # branch element: fewest covering subsets
        best_e = t0[uncovered & 255]
        e = t1[(uncovered >> 8) & 255]
        if e >= 0 and (best_e < 0 or degrees[e] < degrees[best_e]):
            best_e = e
        e = t2[(uncovered >> 16) & 255]
        if e >= 0 and (best_e < 0 or degrees[e] < degrees[best_e]):
            best_e = e
        e = t3[(uncovered >> 24) & 255]
        if e >= 0 and (best_e < 0 or degrees[e] < degrees[best_e]):
            best_e = e
        e = t4[(uncovered >> 32) & 255]
        if e >= 0 and (best_e < 0 or degrees[e] < degrees[best_e]):
            best_e = e
        cand = [m & uncovered for m in elem_cands[best_e]]
        cand.sort(key=int.bit_count, reverse=True)
        cand = list(dict.fromkeys(cand))
        # drop locally dominated candidates
        kept = []
        for g in cand:
            for k in kept:
                if g | k == k:
                    break
            else:
                kept.append(g)
        seen_child = []
        for g in kept:
            child = uncovered & ~g
            if child in seen_child:
                continue
            seen_child.append(child)
            if dfs(child, r - 1):
                return True
        prev = failed.get(uncovered)
        if prev is None or r > prev:
            failed[uncovered] = r
        return False

    k = ub - 1
    while k >= lb and dfs(full, k):
        k -= 1
    return k + 1


def solve_all(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    answers = []
    i = 1
    for _ in range(nums[0]):
        U = nums[i]
        M = nums[i + 1]
        i += 2
        masks = []
        for _ in range(M):
            k = nums[i]
            i += 1
            m = 0
            for e in nums[i:i + k]:
                m |= 1 << e
            i += k
            masks.append(m)
        answers.append(solve_instance(masks, U))
    return ("\n".join(map(str, answers)) + "\n").encode()


def main():
    idir = os.environ.get("MAKEFUN_INPUT_DIR") or (
        "/input" if os.path.isdir("/input") else None)
    if idir:
        names = [n for n in os.listdir(idir) if n.endswith(".in")]
        name = names[0]
        with open(os.path.join(idir, name), "rb") as f:
            out = solve_all(f.read())
        odir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        with open(os.path.join(odir, name[:-3] + ".out"), "wb") as f:
            f.write(out)
    else:
        sys.stdout.buffer.write(solve_all(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
