import glob,sys,numpy as np,cv2
fs=sorted(glob.glob('work/avg/*.npz'),key=lambda f:f.lower()); S=[]
key=sys.argv[1] if len(sys.argv)>1 else 'med'; pat=sys.argv[2:] 
for f in fs:
    z=np.load(f); c=str(z['sort'])
    if pat and c not in pat: continue
    m=z[key]; t=255-np.clip(m*255,0,255).astype(np.uint8); t=cv2.resize(t,None,fx=1/3,fy=1/3,interpolation=cv2.INTER_AREA); 
    W=250; t=cv2.copyMakeBorder(t[:,:W],0,0,0,max(0,W-t.shape[1]),cv2.BORDER_CONSTANT,value=255); t[160,:]=np.minimum(t[160,:],190)
    t=cv2.copyMakeBorder(t,16,1,1,1,cv2.BORDER_CONSTANT,value=230); cv2.putText(t,f'{c} {int(z["n"])}/{int(z["total"])}',(2,12),0,.42,0,1,cv2.LINE_AA); S.append(t)
n=11
while len(S)%n: S.append(np.full_like(S[0],255))
h=len(S)//n; H=(h+1)//2
R=[np.hstack(S[i:i+n]) for i in range(0,len(S),n)]
cv2.imwrite('work/avg_0.png',np.vstack(R[:5])); 
if len(R)>5: cv2.imwrite('work/avg_1.png',np.vstack(R[5:]))
