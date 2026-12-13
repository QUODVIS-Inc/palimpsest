#!/bin/sh
# Mutation testing: run the deliberately broken schemes of quality/mutants.py next to their parents.
set -e
P=""
for m in M1NoDeprecationCheck M2NoFinalDeadCheck M3NeverRenew M4AcceptAll M5RejectAll M6SlowRenewal M7OffByOne M8ErsNoRenewal; do
  P="$P --plugin mutants:$m"
done
export PYTHONPATH=quality
python -m palimpsest.runner --set dev  --n 150 --k 5 --schemes s3t_resign_timed ers_rfc4998 $P --out results/mut_dev.json
python -m palimpsest.runner --set dev3 --n 150 --k 5 --schemes s3t_resign_timed ers_rfc4998 $P --out results/mut_dev3.json
