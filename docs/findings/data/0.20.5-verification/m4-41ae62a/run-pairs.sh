#!/bin/bash
set -euo pipefail
cd /Users/georgepaterson/GitHub/cogkura/cogkura
out=/tmp/cogkura-0205-m4
base=../cogkura-bench/.venv/bin/python
candidate="$out/plain/bin/python"
for i in 1 2 3; do
    for label in baseline candidate; do
        runtime="$base"
        if [[ "$label" == candidate ]]; then runtime="$candidate"; fi
        db="$out/scale-$label-$i.sqlite"
        cp /tmp/cogkura-0205-reference.sqlite "$db"
        "$runtime" scripts/measure_agent_scale.py --database "$db" --samples 100 --output "$out/scale-$label-$i.json"
    done
done
for label in baseline candidate; do
    runtime="$base"
    if [[ "$label" == candidate ]]; then runtime="$candidate"; fi
    db="$out/scenarios-$label.sqlite"
    cp /tmp/cogkura-0205-small.sqlite "$db"
    "$runtime" scripts/measure_0205_scenarios.py --database "$db" --samples 100 --output "$out/scenarios-$label.json"
done
