"""Minimal binary Merkle tree (SHA-256). Odd nodes are paired with themselves."""
import hashlib


def h(*parts):
    m = hashlib.sha256()
    for p in parts:
        m.update(p if isinstance(p, bytes) else str(p).encode())
    return m.digest()


def _up(nodes):
    out = []
    for i in range(0, len(nodes), 2):
        a = nodes[i]
        b = nodes[i + 1] if i + 1 < len(nodes) else nodes[i]
        out.append(h(b"N", a, b))
    return out


def root(leaves):
    if not leaves:
        return h(b"EMPTY")
    n = [h(b"L", x) for x in leaves]
    while len(n) > 1:
        n = _up(n)
    return n[0]


def path(leaves, idx):
    n = [h(b"L", x) for x in leaves]
    p, i = [], idx
    while len(n) > 1:
        sib = i ^ 1
        p.append(n[sib] if sib < len(n) else n[i])
        i //= 2
        n = _up(n)
    return p


def verify_path(leaf, idx, p, rt):
    cur, i = h(b"L", leaf), idx
    for s in p:
        cur = h(b"N", cur, s) if i % 2 == 0 else h(b"N", s, cur)
        i //= 2
    return cur == rt
