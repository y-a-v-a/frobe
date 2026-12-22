#!/bin/sh
# full extraction, from segmented pages to averaged sorts
set -e
export OPENBLAS_NUM_THREADS=1
OPENBLAS_NUM_THREADS=4 python3 tools/label.py front si 6-36
OPENBLAS_NUM_THREADS=4 python3 tools/label.py body si 37-588
python3 tools/marks.py si 6-588
python3 tools/assemble.py
python3 tools/register.py 5
python3 tools/split.py
python3 tools/hyphens.py
python3 tools/register.py 5 si H,H_2,que,que_2,hyphen,hyphen_2,hyphen_3,slash,slash_2
python3 tools/average.py
# running heads: folio numerals and the capitals of the heading fount
python3 tools/capital_lines.py
python3 tools/segment_strips.py
python3 tools/heads.py
python3 tools/register.py 5 top
python3 tools/average.py top
python3 tools/impression.py
python3 tools/halves.py                                                   # precision of the averages

# drawing
tools/redraw.sh
