#!/bin/bash
set -euo pipefail
cd /Users/georgepaterson/GitHub/cogkura/cogkura
BASE=/Users/georgepaterson/GitHub/cogkura/cogkura-bench/.venv/bin/python
CANDIDATE=/tmp/cogkura-0205-v2-wheel
for i in 1 2 3; do
  printf 'Reference baseline %s\n' "$i"
  "$BASE" scripts/measure_agent_scale.py --database /tmp/cogkura-0205-perf/baseline-${i}.sqlite --samples 100 --output /tmp/cogkura-0205-perf/scale-baseline-${i}.json
  printf 'Reference candidate %s\n' "$i"
  PYTHONPATH="$CANDIDATE" "$BASE" scripts/measure_agent_scale.py --database /tmp/cogkura-0205-perf/candidate-${i}.sqlite --samples 100 --output /tmp/cogkura-0205-perf/scale-candidate-${i}.json
done
cp /tmp/cogkura-0205-small.sqlite /tmp/cogkura-0205-perf/scenarios-baseline.sqlite
cp /tmp/cogkura-0205-small.sqlite /tmp/cogkura-0205-perf/scenarios-candidate.sqlite
printf 'Scenario baseline\n'
"$BASE" scripts/measure_0205_scenarios.py --database /tmp/cogkura-0205-perf/scenarios-baseline.sqlite --samples 100 --output /tmp/cogkura-0205-perf/scenarios-baseline.json
printf 'Scenario candidate\n'
PYTHONPATH="$CANDIDATE" "$BASE" scripts/measure_0205_scenarios.py --database /tmp/cogkura-0205-perf/scenarios-candidate.sqlite --samples 100 --output /tmp/cogkura-0205-perf/scenarios-candidate.json
printf 'All paired measurements completed\n'
