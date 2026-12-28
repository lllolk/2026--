#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Activate your existing reproduction environment before running this script.
# This script never installs dependencies or downloads model weights.
python -m experiments.preflight --load-model
python -m unittest experiments.test_core experiments.test_analysis experiments.test_manifest -v
if [ ! -f runs/protocol_v2.json ]; then
  python -m experiments.prepare --refs 15 --seed 20261117
fi
python -m experiments.run --out runs/standard_s42 --scenarios standard --refs 10 --seed 42 --save-examples 4 --resume
python -m experiments.analyze --run runs/standard_s42 --bootstrap 200
python -m experiments.export_cases --run runs/standard_s42 --per-type 3
python -m experiments.compare --runs runs/standard_s42 --out runs/comparison --bootstrap 500
