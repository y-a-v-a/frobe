"""The family has two cuts with the same glyphs and the same widths. CUT=OG or CUT=Punch in the environment says which one is drawn.

OG     the edge of the average print of 1516, ink and all
Punch  an estimate of the metal behind it: see punch.py
"""
import os
CUTS = ('OG', 'Punch'); CUT = os.environ.get('CUT', 'OG'); assert CUT in CUTS, f'CUT is one of {CUTS}'
ufo = lambda cut: f'sources/Frobe-{cut}.ufo'
draft = lambda cut: f'work/draft/Frobe-{cut}.ufo'          # what the scripts draw; hand.py moves it into sources/ and keeps changes made by hand
evidence = lambda cut: f'research/evidence_{cut.lower()}.json'
drawn = lambda cut: f'research/drawn_{cut.lower()}.json'
DRAFT, EVIDENCE = draft(CUT), evidence(CUT)
