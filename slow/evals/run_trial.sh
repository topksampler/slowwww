#!/bin/sh
# The whole Haiku trial (E1, E2, judge, E3, report) in one go. Run from slow/.
# Needs SLOW_API_KEY (read first). Every call is logged to evals/ledger.jsonl; the script stops itself at --cap.
set -e
if [ -z "${SLOW_API_KEY:-${SLOW_ANTHROPIC_KEY:-${ANTHROPIC_API_KEY:-}}}" ]; then echo "no API key: set SLOW_API_KEY" >&2; exit 1; fi
H="python3 evals/haiku.py --cap ${CAP:-2.00}"
for e in low medium high; do $H issue --run e1-$e --effort $e --pdf; done   # E1: effort
for i in 2 3; do $H issue --run e2-med-$i --effort medium; done           # E2: run to run spread
for r in e1-low e1-medium e1-high e2-med-2 e2-med-3; do $H judge --run $r; done
$H judge --run e1-medium --model claude-opus-5-5                            # E3: stronger judge
$H report
