"""Running heads: small capitals (Latin side) and folio numerals. Appends instances (copy 'top') to work/inst_top.pkl"""
import json, glob, pickle, numpy as np, cv2, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from cluster import one
from classify import ncc, sheet
from blobs import PITCH
LAB = {'V': '2 10 23 32 61 62 78 111 163 195 239', 'N': '7 33 59 81 122 197 240', 'E': '9 31 34 65 97 117 143 184 200 209 245', 'O': '11 14 105 169 237', 'L': '15 17 27',
       'A': '19 20 71 74 77 84 88 136 176 218', 'I': '29 75 85 137 141', 'T': '36 72 113 115', 'G': '37 70', 'D': '43 87 178 221 222', 'S': '44 60 96 101 213 224', 'C': '80 91 98 131 161 170',
       'M': '76 93 102 120 121 138 146 152 153 175 180 182 207 229', 'P': '129 174 208 215', 'H': '168 189 251', 'R': '173 185 192 216 242',
       '#2': '103 147 157 187 193', '#7': '127 183 250', '#5': '132 142', '#3': '165 181 211', '#6': '158 177 247', '#4': '167 202 217 241', '#8': '186 201 205 231', '#9': '196 204'}
def folio(n):
    if 33 <= n <= 356: return str(n - 32)
    if n >= 360: return str(n - 356)
    return ''

if __name__ == '__main__':
    if sys.argv[1:] == ['extra']:                                              # B F Q X Y: read by eye from the front matter lines (work/capblobs.npz)
        z = np.load('work/capblobs.npz'); T = np.load('research/templates_heads.npz'); keep = [i for i, n in enumerate(T['names']) if n[0] not in 'BFQXY']
        X = {'B': [5, 9, 15, 22, 24, 68, 114], 'F': [16, 17, 18, 23, 25, 26, 30, 50, 79, 116], 'Q': [7, 8, 40], 'X': [6, 10, 11, 19, 20, 21, 56], 'Y': [1]}
        A = [(np.clip(z['F'][z['ii'][i]], 0, 1.2) * 200).astype(np.uint8) for c in X for i in X[c]]; N = [c + '.sc' for c in X for i in X[c]]
        np.savez_compressed('research/templates_heads.npz', T=np.concatenate([T['T'][keep], np.array(A)]), names=np.concatenate([T['names'][keep], N])); sys.exit()
    if sys.argv[1:] == ['templates']:
        z = np.load('work/cl_top.npz'); T = []; N = []
        for c, ids in LAB.items():
            for i in ids.split(): T.append((np.clip(z['means'][int(i)], 0, 1.2) * 200).astype(np.uint8)); N.append(c + ('' if c[0] == '#' else '.sc'))
        np.savez_compressed('research/templates_heads.npz', T=np.array(T), names=np.array(N)); print(len(N)); sys.exit()
    pages = sorted(int(f[-9:-5]) for f in glob.glob('work/seg/top_*.json'))
    with ProcessPoolExecutor(2) as ex: r = list(ex.map(one, [('top', p) for p in pages]))
    F = np.concatenate([x for x, _ in r]); R = np.concatenate([y for _, y in r]); z = np.load('research/templates_heads.npz'); T = z['T'].astype(np.float32) / 200; N = z['names']
    C, _ = ncc(F, T); U = np.array(sorted(set(N))); G = np.stack([C[:, N == u].max(1) for u in U], 1); k = G.argmax(1); best = G.max(1); cls = U[k]
    out = []; miss = Counter()
    for p in pages:
        ii = np.where((R[:, 0] == p) & (R[:, 6] > 45))[0]
        if len(ii) == 0: continue
        w = cv2.imread(f'scans/top/{p:04d}.jpg', 0).shape[1]; ii = ii[np.argsort(R[ii, 2])]; S = folio(p) if p < 1000 else ''
        big = [i for i in ii if R[i, 5] > 17 and R[i, 4] > 7 and R[i, 5] < 60]
        grp = big[-len(S):] if p % 2 else big[:len(S)]; ok = len(S) > 0 and len(grp) == len(S)
        if ok:                                                              # the folio must stand apart from the heading and be tight itself
            g = [R[b, 2] - R[a, 2] - R[a, 4] for a, b in zip(grp[:-1], grp[1:])]; other = big[-len(S) - 1] if p % 2 and len(big) > len(S) else (big[len(S)] if len(big) > len(S) else None)
            sep = 99 if other is None else (R[grp[0], 2] - R[other, 2] - R[other, 4] if p % 2 else R[other, 2] - R[grp[-1], 2] - R[grp[-1], 4]); ok = all(-3 < x < 16 for x in g) and sep > 30
        if ok:
            for i, d in zip(grp, S):
                t = '#' + d; q = G[i, list(U).index(t)] if t in U else .95
                if q < .86: miss[t] += 1; continue
                out.append((i, t, float(q)))
        used = {i for i in grp} if ok else set()
        for i in ii:
            if i not in used and (p > 1000 or R[i, 2] > .5 * w) and best[i] > (.92 if cls[i][0] not in 'BFQXY' else {'F': .95}.get(cls[i][0], .88)) and cls[i][0] != '#': out.append((i, str(cls[i]), float(best[i])))
    from blobs import load
    inst = []
    for i, c, q in out:
        p, b, x, y, wd, h, a, j, base = R[i]; inst.append(dict(sort=c, copy='top', page=int(p), line=0, x=x, y=y, w=wd, h=h, area=a, base=base, s=83.35, ids=[int(b)], score=q, margin=0, right=x + wd, dotdx=None))
    pickle.dump(inst, open('work/inst_top.pkl', 'wb')); print(len(inst), Counter(i['sort'] for i in inst).most_common(), 'rejected', dict(miss))
    Z = [i for i, c, q in out if c[0] in 'BFQXY']; sheet([F[i] for i in Z], [f'{cls[i]} {int(R[i, 0])} {best[i]:.2f}' for i in Z], 'work/heads_rare.png')
    M = {}
    for i, c, q in out: M.setdefault(c, []).append(F[i])
    ks = sorted(M); sheet([np.mean(M[c], 0) for c in ks], [f'{c} {len(M[c])}' for c in ks], 'work/heads.png')
