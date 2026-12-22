"""More than half of the nines in the folio numbers are a 6 turned upside down. Tells the two apart, relabels the turned ones
#9 -> #9_2 in inst_top.pkl and reg_top.pkl, and writes the evidence to research/nines.json.
Run after `register.py 5 top`, then register '#9,#9_2' again."""
import json, pickle, numpy as np, cv2
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from average import grab
from halves import edge, gap


def fit(a, b):
    """b moved over a: best correlation, and both in one frame. Only where b covers most of a's ink; on blank paper the measure means nothing."""
    ys, xs = np.nonzero(b > .05); t = b[max(ys.min() - 6, 0):ys.max() + 7, max(xs.min() - 6, 0):xs.max() + 7]; a = np.pad(a, 60); r = cv2.matchTemplate(a, t, cv2.TM_CCOEFF_NORMED)
    r[cv2.matchTemplate(a, np.ones_like(t), cv2.TM_CCORR) < .8 * a.sum()] = -1; y, x = np.unravel_index(r.argmax(), r.shape); f = np.zeros_like(a); f[y:y + t.shape[0], x:x + t.shape[1]] = t; return float(r.max()), a, f


if __name__ == '__main__':
    T = pickle.load(open('work/reg_top.pkl', 'rb')); J = pickle.load(open('work/inst_top.pkl', 'rb'))
    for i in T + J: i['sort'] = i['sort'].replace('#9_2', '#9')

    def stack(s):
        v = [(k, i) for k, i in enumerate(T) if i['sort'] == s and i.get('q', 0) > .7]; P = {}
        for p in sorted({i['page'] for _, i in v}): P.update(dict(grab((p, [(k, i) for k, i in v if i['page'] == p], 'top'))))
        return P
    med = lambda v: np.median(np.stack(v), 0).astype(np.float32) / 200
    S = list(stack('#6').values()); turned = med(S)[::-1, ::-1].copy(); P = stack('#9'); ks = list(P); X = np.stack([cv2.resize(P[k], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) for k in ks]).astype(np.float32).reshape(len(ks), -1)
    la = KMeans(2, n_init=10, random_state=0).fit_predict(PCA(5, random_state=0).fit_transform(X)); F = [fit(med([P[k] for k, l in zip(ks, la) if l == c]), turned) for c in (0, 1)]; six = int(F[1][0] > F[0][0]); mark = {(T[k]['page'], T[k]['ids'][0]) for k, l in zip(ks, la) if l == six}
    for i in T + J:
        if i['sort'] == '#9' and (i['page'], i['ids'][0]) in mark: i['sort'] = '#9_2'
    out = dict(nines=int((la != six).sum()), turned_sixes=int((la == six).sum()), turned_like_6=round(F[six][0], 3), real_like_6=round(F[1 - six][0], 3), six_like_itself=round(fit(med(S[::2]), med(S[1::2]))[0], 3), edges_apart=round(float(np.sqrt((gap(edge(F[six][1]), edge(F[six][2])) ** 2).mean())), 1), pages_turned=sorted(p for p, _ in mark))
    json.dump(out, open('research/nines.json', 'w')); print(out); pickle.dump(T, open('work/reg_top.pkl', 'wb')); pickle.dump(J, open('work/inst_top.pkl', 'wb'))
