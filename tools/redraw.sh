#!/bin/sh
# from averaged sorts to fonts (a minute or so)
set -e
export OPENBLAS_NUM_THREADS=2
python3 tools/metrics.py
python3 tools/draw.py
python3 tools/supplement.py
python3 tools/build.py
python3 tools/web_data.py
python3 tools/verify.py 8 14 34 190 262
