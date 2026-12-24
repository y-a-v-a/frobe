"""Contact sheet of clusters in context: ctx.py rest_name copy out.png id id id..."""
import sys; sys.path[:0] = ['tools/measure', 'tools/draw']
import numpy as np, cv2
from blobs import load
def ctx(npz, copy, out, ids, n=7, key='lab', W=260, L=100):
    r=np.load(npz); R=r['R']; cache={}; rows=[]
    for k in ids:
        ii=np.where(r[key]==k)[0]; ii=ii[np.linspace(0,len(ii)-1,min(n,len(ii))).astype(int)] if len(ii) else ii; row=[]
        for i in ii:
            p,_,x,y,w,h,a,j,b=R[i].astype(int)
            if p not in cache:
                if len(cache)>12: cache.pop(next(iter(cache)))
                cache[p]=load(copy,p)[1]
            im=cache[p][max(b-75,0):b+40, max(x-L,0):x-L+W]; im=cv2.copyMakeBorder(im,0,115-im.shape[0],0,W-im.shape[1],cv2.BORDER_CONSTANT)
            t=255-np.clip(im*255,0,255).astype(np.uint8); cv2.line(t,(L,112),(L+w,112),0,2); cv2.putText(t,str(p),(W-30,12),0,.35,0,1); row.append(t)
        while len(row)<n: row.append(np.full((115,W),255,np.uint8))
        row=np.hstack(row); cv2.putText(row,str(k),(2,14),0,.5,0,1); cv2.line(row,(0,0),(row.shape[1],0),150,1); rows.append(row)
    cv2.imwrite(out,np.vstack(rows))
if __name__=='__main__':
    ids=[int(a) if a.isdigit() else a for a in sys.argv[4:]]
    ctx(sys.argv[1],sys.argv[2],sys.argv[3],ids,key='lab' if isinstance(ids[0],int) else 'cls')
