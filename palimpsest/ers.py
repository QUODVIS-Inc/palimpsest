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
    """PartialHashtree lists for the leaf at idx (leaf's own hash included in the first list)."""
    lists, i = [], idx
    for lv in levels[:-1]:
        s = i - (i % 2)
        lists.append(sorted(lv[s:s + 2]))
        i //= 2
    return lists


def check(leaf, lists, rt, hid):
    cur = leaf
    for grp in lists:
        if cur not in grp:
            return False
        cur = hh(hid, b"".join(sorted(grp)))
    return cur == rt
