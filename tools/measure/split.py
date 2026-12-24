"""Two sorts turn out to exist in two versions (see variants.py). Relabel the rarer version X -> X_2 in inst.pkl and reg.pkl,
so that each is registered, averaged and measured on its own. Run before the last `register.py 5 si H,H_2,que,que_2`."""
import pickle, numpy as np
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from variants import grab
if __name__ == '__main__':
    I = pickle.load(open('work/reg.pkl', 'rb')); second = set()
    for i in I:
        if i['sort'] in ('H_2', 'que_2'): i['sort'] = i['sort'][:-2]
    for c, (r0, r1, c0, c1) in {'H': (0, 1, 0, .4), 'que': (.8, 1, 0, 1)}.items():               # the part of the window (rows, columns) where the versions differ
        pg = defaultdict(list)
        for k, i in enumerate(I):
            if i['sort'] == c and i.get('q', 0) > .9: pg[i['page']].append((k, i))
        with ProcessPoolExecutor(4) as ex: out = [x for r in ex.map(grab, sorted(pg.items())) for x in r]
        w = min(P.shape[1] for _, P in out); X = np.stack([P[:, :w] for _, P in out]).astype(np.float32); h = X.shape[1]; X = X[:, int(r0 * h):int(r1 * h), int(c0 * w):int(c1 * w)]; m = X.mean(0); D = (X - m).reshape(len(X), -1); e = (m * (1 - m)).ravel(); e /= np.linalg.norm(e); D -= np.outer(D @ e, e)
        la = KMeans(2, n_init=10, random_state=0).fit_predict(PCA(3, random_state=0).fit_transform(D)); few = int((la == 1).sum() < (la == 0).sum()); print(c, (la != few).sum(), 'and', (la == few).sum())
        for (k, _), l in zip(out, la):
            if l == few: I[k]['sort'] = c + '_2'; second.add((I[k]['page'], I[k]['ids'][0]))
    J = pickle.load(open('work/inst.pkl', 'rb'))
    for i in J:
        if i['sort'] in ('H', 'H_2', 'que', 'que_2'): i['sort'] = i['sort'].replace('_2', '') + ('_2' if (i['page'], i['ids'][0]) in second else '')
    pickle.dump(I, open('work/reg.pkl', 'wb')); pickle.dump(J, open('work/inst.pkl', 'wb'))
