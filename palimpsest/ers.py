"""Reduced hash trees as in RFC 4998 section 4: every group of sibling hashes is sorted in
binary order, concatenated and hashed. Groups here have at most two members (the RFC allows
any size)."""
import hashlib


def hh(hid, *parts):
    m = hashlib.new(hid)
    for p in parts:
        m.update(p if isinstance(p, bytes) else str(p).encode())
    return m.digest()


def build(leaves, hid):
    levels, cur = [list(leaves)], list(leaves)
    while len(cur) > 1:
        cur = [hh(hid, b"".join(sorted(cur[i:i + 2]))) for i in range(0, len(cur), 2)]
        levels.append(cur)
    return levels


def root(levels):
    return levels[-1][0]


def reduce(levels, idx):
    """PartialHashtree lists for the leaf at idx, as in RFC 4998 section 4.2: the first list holds
    the leaf's own hash and its siblings; every later list holds only the siblings, because the
    verifier computes the missing hash from the level below."""
    lists, i = [], idx
    for n, lv in enumerate(levels[:-1]):
        s = i - (i % 2)
        grp = lv[s:s + 2]
        lists.append(sorted(grp) if n == 0 else [h for j, h in enumerate(grp, s) if j != i])
        i //= 2
    return lists


def check(leaf, lists, rt, hid):
    """Verification of a reduced hash tree (RFC 4998 section 4.3). The leaf must be in the first
    list; for later lists the hash computed from the level below is added to the list. Real
    records show two more forms, both accepted: a producer that already wrote the computed hash
    into the list, and a single leaf with no tree (its hash is the imprint)."""
    if len(lists) == 1 and len(lists[0]) == 1:
        return leaf == lists[0][0] and (leaf == rt or hh(hid, leaf) == rt)
    cands = {leaf}
    for n, grp in enumerate(lists):
        nxt = set()
        for cur in cands:
            if n == 0:
                if cur not in grp:
                    continue
                nxt.add(hh(hid, b"".join(sorted(grp))))
            else:
                nxt.add(hh(hid, b"".join(sorted(grp + [cur]))))
                if cur in grp:
                    nxt.add(hh(hid, b"".join(sorted(grp))))
        cands = nxt
    return rt in cands
