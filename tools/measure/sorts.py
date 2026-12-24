"""Froben's type case -> font glyphs.

SORT: label used in the extraction -> (glyph name, unicode or None, note)
status 'attested'  : drawn from impressions of that very sort
       'supplement': not in Froben's case; made from parts of attested sorts (see supplement.py)
"""
from string import ascii_lowercase, ascii_uppercase
SORT = {}
for c in 'abcdefghiklmnopqrstuxyz': SORT[c] = (c, ord(c), '')
for c in 'ABCDEFGHIKLMNOPQRSTVXYZ': SORT[c] = (c, ord(c), '')
SORT.update({
    'longs': ('longs', 0x17F, 'long s'), 'longs_t': ('longs_t', 0xFB05, 'ligature, long s + t'), 'longs_longs': ('longs_longs', None, 'ligature, long s + long s'),
    'c_t': ('c_t', None, 'ligature'), 'f_f': ('f_f', 0xFB00, 'ligature'), 'f_l': ('f_l', 0xFB02, 'ligature'), 'ij': ('ij', 0x133, 'ligature for final -ii'),
    'ae': ('ae', 0xE6, ''), 'oe': ('oe', 0x153, ''), 'ampersand': ('ampersand', 0x26, ''),
    'a~': ('atilde', 0xE3, 'am / an'), 'e~': ('etilde', 0x1EBD, 'em / en'), 'i~': ('itilde', 0x129, 'im / in'), 'o~': ('otilde', 0xF5, 'om / on'), 'u~': ('utilde', 0x169, 'um / un'),
    'n~': ('ntilde', 0xF1, 'nn, or a contraction'), 'm~': ('mtilde', None, 'mm, or a contraction'), 'p~': ('ptilde', None, 'prae / pre'), 'q~': ('qtilde', None, 'quae / qua'),
    'que': ('que', 0xE8BF, 'que (q + et)'), 'que~': ('quam', None, 'quam (q + et with double tilde)'), 'p_per': ('per', 0xA751, 'per / par'), 'p_ro': ('pro', 0xA753, 'pro'),
    'q_stroke': ('qui', 0xA757, 'qui'), 'q_uod': ('quod', 0xA759, 'quod'), 'rum': ('rum', 0xA75D, '-rum'), 'usmod': ('us', 0xA770, '-us'), 'd_hook': ('d_er', None, 'd with hook, in qd = quod'),
    'd_stroke': ('dcroat', 0x111, 'd with stroke, in qd = quod'), 'l_hook': ('l_er', None, 'l with hook, in epla = epistola, pplo = populo'), 't^': ('tur', None, 't with hook, -tur / ter'), 'v_er': ('ver', 0xA75F, 'ver'), 'Q_z': ('Quod', None, 'Quod, in all but one case "Quod si"'),
    'H_2': ('H.alt', None, 'second casting of H, with its left serifs whole'), 'que_2': ('que.alt', None, 'second que sort, flat foot'),
    'period': ('period', 0x2E, ''), 'comma': ('comma', 0x2C, ''), 'colon': ('colon', 0x3A, 'rare; its upper dot took ink badly'), 'semicolon': ('semicolon', 0x3B, 'the question mark of the Greek type, set once in the Latin (Acts 17)'), 'question': ('question', 0x3F, ''),
    'parenleft': ('parenleft', 0x28, ''), 'parenright': ('parenright', 0x29, ''), 'dotlessi': ('dotlessi', 0x131, ''), 'hyphen': ('hyphen', 0x2D, 'the common short sloped hyphen'), 'hyphen_2': ('hyphen.mid', None, 'sloped hyphen, middle length'), 'hyphen_3': ('hyphen.long', None, 'long sloped hyphen'),
    'slash': ('slash', 0x2F, 'long steep hyphen; the usual one next to the short sloped one'), 'slash_2': ('slash.short', None, 'short steep hyphen'),
})
for d, n in zip('0123456789', 'zero one two three four five six seven eight nine'.split()): SORT['#' + d] = (n, 0x30 + int(d), 'from folio numerals')
SORT['#9_2'] = ('nine.alt', None, 'a 6 turned upside down; more than half of the nines in the folio numbers are')
for c in 'ABCDEFGHIKLMNOPQRSTVXYZ': SORT[c + '.sc'] = (c.lower() + '.sc', None, 'capital of the heading fount')
SORT['R_rum.sc'] = ('rum.alt', 0xA776, 'second -rum sort, a small capital R; mixed freely with the other')
