#!/bin/sh
# Usage: experiment/run_arm.sh <arm> <model> <reasoning-effort>
# Answers the test articles of every day with one model or strategy, through the Weflayr gateway.
# Two passes: the second one retries the articles whose call failed in the first.
arm=$1; model=$2; effort=$3
.venv/bin/python experiment/prepare_run.py "$arm"
for pass in 1 2; do
  for d in runs/"$arm"/data/*/; do
    .venv/bin/python pipeline.py analyze --date "$(basename "$d")" --backend weflayr --model "$model" \
      --reasoning-effort "$effort" --call-name "hn-capsule-$arm" --data-root "runs/$arm/data" --workers 15 \
      | grep -E 'Error' | cut -c1-300
  done
done
echo "$arm: $(find runs/"$arm"/data -name response.md | wc -l | tr -d ' ') responses of $(find runs/"$arm"/data -name prompt.md | wc -l | tr -d ' ')"
