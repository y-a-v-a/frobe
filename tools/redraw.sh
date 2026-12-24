#!/bin/sh
# from averaged sorts to fonts, both cuts; letters changed by hand are kept, see tools/draw/hand.py (eight minutes or so)
set -e
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=tools/measure:tools/draw:tools/site
python3 tools/measure/metrics.py
for CUT in OG Punch; do
  export CUT
  python3 tools/draw/draw.py
  python3 tools/draw/supplement.py
  python3 tools/draw/compose.py
done
python3 tools/draw/hand.py place
python3 tools/draw/build.py
[ -f research/castings.json ] || python3 tools/measure/castings.py
[ -f research/cases.json ] || python3 tools/measure/cases.py
python3 tools/site/web_data.py
for c in OG Punch; do CUT=$c python3 tools/measure/verify.py 8 14 34 190 262; done
