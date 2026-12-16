# Scope of the renewal model, and what it does not conclude (PAL-51)

2026-12-16.

## What the results apply to

All renewal-order results in this repository assume:

1. **A single relevant evidence path** per object. One sequence of archive timestamps is being renewed, and protection
   is read off that sequence.
2. **No independently sufficient surviving evidence path.** No second hash tree, second evidence record or external
   proof of existence remains valid for the object after the modeled loss of trust.
3. **Renewal is required before the modeled loss of trust.** New evidence that becomes usable at or after the break time
   does not count.
4. **Explicit commitment semantics.** When renewed evidence becomes usable is a stated input (G1-G4).

BSI TR-03125 M.3 recommends maintaining redundant hash trees with different hash algorithms. An archive operated that way
is outside condition 2.

## Minimal counterexample

Object `x` has two evidence records, one over a tree built with hash `H1`, one over a tree built with hash `H2`. `H1`
loses trust at time 10, `H2` at time 40. Renewal of the `H1` record would commit at time 15.

- The renewal of the `H1` record was not completed before time 10.
- Evidence continuity for `x` is nevertheless maintained at time 10, through the `H2` record.

Under condition 2 the second record does not exist and the model reports loss of continuity. The difference comes
entirely from the assumption. Test: `test_an_independent_surviving_path_breaks_the_step_from_unfinished_renewal_to_lost_continuity`.

## Five statements that must not be merged

| | Statement | Does this repository measure it? | Does it follow from the previous row? |
| --- | --- | --- | --- |
| 1 | A renewal was not completed before time z | **Yes**, in the model | - |
| 2 | Modeled evidence continuity for the object was lost at z | **Yes**, under conditions 1-4 | Only under conditions 1-4 |
| 3 | A verifier cannot validate the record in practice | **No** | No. Depends on verifier policy, other evidence, trust anchors, available material |
| 4 | A forged record can be produced and accepted | **No** | No. Loss of trust in a hash function is not a demonstrated attack on a given record |
| 5 | The record is legally invalid or has no evidential value | **No** | No. That is a question of law and of the facts of a case |

## Wording for the paper

Use: "objects whose renewed evidence was not in place before the modeled loss of trust". Avoid: "lost records",
"invalid records", "forgeable records", "records without legal value".
