"""Resource-sensitive evidence renewal (PAL-24). Continuous time, deterministic, event-driven.

All three profiles reduce to the same executor. Work items are processed in a given order by one executor, grouped
into batches; a batch is *committed* when a new timestamp over it has been obtained, and the records behind its items
are protected from that moment and not before.

    profile A  aggregated timestamp renewal   item = one existing latest timestamp and the records under it
    profile B  hash-tree renewal              item = one data object; read and hash stages
    profile C  document-level renewal         item = one document; batch size 1

Times are in any one unit chosen by the caller. A record is continuous through a break at time z iff its commit time
is strictly before z. Nothing in this module reads a break time when deciding what to do: z enters only in
`protected`, which is scoring.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Item:
    key: str
    stages: tuple           # processing time of each stage, e.g. (read, hash) or (total,)
    records: int = 1        # how many records this item protects when its batch commits


@dataclass(frozen=True)
class Batching:
    size: int | None = 1        # items per batch; None means one batch over everything
    overhead: float = 0.0       # executor-independent time to build the batch's tree
    latency: float = 0.0        # time from request to token

    def split(self, items):
        n = len(items)
        b = n if self.size is None else self.size
        if b is not None and n and b < 1:
            raise ValueError("batch size must be at least 1")
        return [items[i:i + b] for i in range(0, n, b)] if n else []


def finish_times(items, start=0.0, pipelined=False):
    """Time at which the last stage of each item ends, in the given order.

    Serial: one item at a time, stages added. Pipelined: a permutation flow shop, in which stage s of item i can
    start when stage s of item i-1 and stage s-1 of item i have both ended (I/O and CPU overlap).
    """
    out = []
    if not pipelined:
        t = start
        for it in items:
            t += sum(it.stages)
            out.append(t)
        return out
    width = max((len(it.stages) for it in items), default=0)
    free = [start] * width
    for it in items:
        t = start
        for s, d in enumerate(it.stages):
            t = max(t, free[s]) + d
            free[s] = t
        out.append(t)
    return out


def commit_times(items, batching=Batching(), start=0.0, pipelined=False):
    """Commit time of each item, in the given order."""
    done = finish_times(items, start, pipelined)
    out, i = [], 0
    for batch in batching.split(list(items)):
        i += len(batch)
        out += [done[i - 1] + batching.overhead + batching.latency] * len(batch)
    return out


def protected(items, commits, z):
    """Records whose evidence was renewed strictly before a break at time z. Scoring only."""
    return sum(it.records for it, t in zip(items, commits) if t < z)


# ------------------------------------------------------------------ item builders for the three profiles
def timestamp_items(groups, evidence_read, per_record_update):
    """Profile A. `groups` is the number of records under each existing latest timestamp.

    No data object is read. Work is one evidence read per existing timestamp plus one evidence-record update per
    record (each record's evidence gains its path into the new tree).
    """
    return [Item(f"ts{i}", (evidence_read + per_record_update * n,), n) for i, n in enumerate(groups)]


def hash_tree_items(sizes, read_bandwidth, hash_throughput, per_object=0.0):
    """Profile B. One item per data object, with a read stage and a hash stage."""
    return [Item(f"obj{i}", (per_object + b / read_bandwidth, b / hash_throughput)) for i, b in enumerate(sizes)]


def document_items(sizes, fixed, bandwidth):
    """Profile C2: fixed cost plus size-dependent cost. C1 is bandwidth=inf; C3 is any other list of Items."""
    return [Item(f"doc{i}", (fixed + (0.0 if math.isinf(bandwidth) else b / bandwidth),)) for i, b in enumerate(sizes)]


# ------------------------------------------------------------------ normalised workload
def workload_ratio(items, window, pipelined=False):
    """lambda = T_full_pass / W_eff. None if there is nothing to do; inf if there is work and no window."""
    if not items:
        return None
    full = finish_times(items, 0.0, pipelined)[-1]
    return math.inf if window <= 0 else full / window
