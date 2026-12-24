"""python3 tools/test/hand_test.py   Does a redraw keep changes made by hand? Needs only ufoLib2."""
import os, sys, tempfile, unittest, ufoLib2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../draw'))
import hand
from ufoLib2.objects import Contour, Point


def font(**glyphs):
    """name=(width, x of the right side) makes a box, name=(width, 'base') a reference."""
    f = ufoLib2.Font()
    for n, (w, x) in glyphs.items():
        g = f.newGlyph(n); g.width = w
        if isinstance(x, str): g.getPen().addComponent(x, (1, 0, 0, 1, 0, 0))
        else: g.contours.append(Contour([Point(*p, 'line') for p in ((0, 0), (x, 0), (x, 700), (0, 700))]))
    return f


marks = lambda f: {g.name: hand.fingerprint(g) for g in f}
right = lambda f, n: max(p.x for p in f[n].contours[0].points)


class Hand(unittest.TestCase):
    def setUp(s): s.drawn = font(R=(600, 500), O=(700, 600), Racute=(600, 'R')); s.old = marks(s.drawn); s.mine = font(R=(600, 500), O=(700, 600), Racute=(600, 'R'))

    def test_nothing_changed(s): s.assertEqual(hand.merge(s.mine, s.drawn, s.old), (s.old, [], [])); s.assertEqual(marks(s.mine), s.old)

    def test_a_change_survives_again_and_again(s):
        s.mine['R'].contours[0].points[1].x = 508
        for _ in range(3): s.old, kept, other = hand.merge(s.mine, font(R=(600, 500), O=(700, 600), Racute=(600, 'R')), s.old); s.assertEqual((kept, other, s.mine['R'].contours[0].points[1].x), (['R'], [], 508))

    def test_better_drawing_replaces_only_what_was_not_touched(s):
        s.mine['R'].width = 610; now, kept, other = hand.merge(s.mine, font(R=(600, 490), O=(700, 590), Racute=(600, 'R')), s.old)
        s.assertEqual((kept, other, s.mine['R'].width, right(s.mine, 'R'), right(s.mine, 'O')), (['R'], ['R'], 610, 500, 590)); s.assertEqual(hand.compare(s.mine, now)[0], ['R'])

    def test_added_removed_and_kerning_stay(s):
        s.mine.newGlyph('mine').width = 300; del s.mine['O']; s.mine.kerning[('R', 'mine')] = -20; now, *_ = hand.merge(s.mine, s.drawn, s.old)
        s.assertEqual(({g.name for g in s.mine}, s.mine.kerning[('R', 'mine')], hand.compare(s.mine, now)), ({'R', 'Racute', 'mine'}, -20, ([], ['mine'], ['O'])))

    def test_new_and_dropped_drawings(s): hand.merge(s.mine, font(R=(600, 500), Racute=(600, 'R'), Q=(700, 650)), s.old); s.assertEqual({g.name for g in s.mine}, {'R', 'Racute', 'Q'})

    def test_other_start_point_or_color_is_no_change(s):
        c = s.mine['R'].contours[0]; c.points = c.points[2:] + c.points[:2]; s.mine['R'].markColor = '1,0,0,1'; s.assertEqual(hand.compare(s.mine, s.old), ([], [], []))

    def test_width_part_and_code_point_are_changes(s):
        s.mine['O'].width = 701; s.mine['Racute'].components[0].transformation = (1, 0, 0, 1, 3, 0); s.mine['R'].unicodes = [82]; s.assertEqual(hand.compare(s.mine, s.old)[0], ['O', 'R', 'Racute'])

    def test_without_a_record_nothing_is_overwritten(s):
        with tempfile.TemporaryDirectory() as d:
            was = os.getcwd(); os.chdir(d); os.makedirs('sources'); os.makedirs('work/draft')
            try:
                s.mine.save(hand.ufo('OG')); s.drawn.save(hand.draft('OG'))
                with s.assertRaises(SystemExit): hand.place('OG')
            finally: os.chdir(was)


if __name__ == '__main__': unittest.main()
