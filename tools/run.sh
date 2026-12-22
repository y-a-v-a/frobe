#!/bin/sh
# The whole way from the scans to the fonts. Slow, and it wants 8 GB of memory and a few GB of disk. Needs requirements.txt and
# a case-sensitive file system (H.npz next to h.npz): on macOS use a case-sensitive volume for this folder.
set -e
cd "$(dirname "$0")/.."; mkdir -p scans work
export OPENBLAS_NUM_THREADS=1
python3 tools/fetch.py
python3 tools/segment.py si 5-588
python3 tools/segment.py rome 160-500                                     # the second copy, only for K, k and Y
# sorts are named with the templates in research/, which were labelled by eye (cluster.py, seeds.py, research/labels_pass*.txt)
OPENBLAS_NUM_THREADS=4 python3 tools/label.py front si 6-36
OPENBLAS_NUM_THREADS=4 python3 tools/label.py body si 37-588
python3 tools/marks.py si 6-588
python3 tools/assemble.py
python3 tools/register.py 5
python3 tools/split.py
python3 tools/hyphens.py
python3 tools/capital_lines.py
python3 tools/segment_strips.py
python3 tools/heads.py                                                    # running heads: folio numerals and the capitals of the heading fount
python3 tools/colons.py
python3 tools/semicolon.py
python3 tools/register.py 5 si H,H_2,que,que_2,hyphen,hyphen_2,hyphen_3,slash,slash_2,colon,semicolon
python3 tools/average.py
python3 tools/register.py 5 top
python3 tools/nines.py                                                    # a turned 6 is not a 9
python3 tools/register.py 5 top '#9,#9_2'
python3 tools/average.py top
python3 tools/greek.py find                                               # the accents and the mu of the facing Greek
python3 tools/greek.py label
python3 tools/greek.py more
python3 tools/register.py 4 greek
python3 tools/average.py greek
python3 tools/greek.py compare
python3 tools/greek.py control
python3 tools/greek_cases.py
python3 tools/impression.py
python3 tools/rome.py label
python3 tools/rome.py average
python3 tools/halves.py                                                   # precision of the averages

# drawing
tools/redraw.sh
