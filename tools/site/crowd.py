"""python3 tools/site/crowd.py [seed]   Packs small words for yes, no and maybe around the large ones on the sheet "Quot homines" (web/js/sheets.js).
Writes web/data/crowd.js, one [text, x, y, size, turn, color] per word. The large words are listed in BIG and have to match those on the sheet."""
import json, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 7); ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'); P=ROOT+'/fonts/Frobe-Punch.otf'; B=70; W,H=1000+2*B,900+B
F=lambda s: ImageFont.truetype(P,s)
BIG = [('Quot', 36, 268, 336, 0), ('homines', 188, 478, 262, 0), ('tot', 796, 40, 300, 90), ('sententiæ', 44, 738, 284, 0)]
def draw(t,s,turn):
    f=F(s); b=f.getbbox(t,anchor='ls'); pad=6; w,h=b[2]-b[0]+2*pad,b[3]-b[1]+2*pad; im=Image.new('L',(w,h),0); ox,oy=pad-b[0],pad-b[1]; ImageDraw.Draw(im).text((ox,oy),t,font=f,fill=255,anchor='ls')
    # returns image turned clockwise by turn degrees and where the origin went
    if turn==0: return im,ox,oy
    if turn==90: return im.transpose(Image.ROTATE_270),h-oy,ox
    if turn==-90: return im.transpose(Image.ROTATE_90),oy,w-ox
    return im.transpose(Image.ROTATE_180),w-ox,h-oy
occ=Image.new('L',(W,H),0)
for t,x,y,s,turn in BIG:
    im,ox,oy=draw(t,s,turn); occ.paste(255,(x-ox+B,y-oy+B),im)
import numpy as np
from scipy.signal import fftconvolve
from scipy.ndimage import binary_dilation
o=np.array(occ)>90; o=binary_dilation(o,iterations=6); o[790+B:]=True
words='ja nee yes no oui non sic sed maar minime certe forsan ita etiam but mais aber nein tak nie áno igen nem já ei kyllä jo nej sim não da nu si però pero jā nē taip ne ano však ale men en & nope hm? tja! och wel jein doch eh! quid? cur? où? hoezo? never always soms immer vielleicht peut-être misschien perhaps quizá forse kanske może snad talán ehkä évidemment natürlich graag liever net basta jamais toujours alltid aldri nigdy zawsze'.split()
out=[]; sizes=[92,80,70,62,56,50,46,42,38,34,31,28,26,24,22,20,19,18,17,16]; k=0
cols=['k']*6+['r']*3+['b']*3
for s in sizes:
    miss=0; n=0
    while miss<8 and n<(4 if s>60 else 7 if s>40 else 14 if s>24 else 30):
        t=random.choice(words); turn=random.choice([0,0,90,-90,90,-90,180]); 
        if sum(q[0]==t for q in out)>2: miss+=.3; continue
        im,ox,oy=draw(t,s,turn); m=np.array(im)>90
        g=1+s//22; m=binary_dilation(m,iterations=g)
        c=fftconvolve(o.astype(float),m[::-1,::-1].astype(float),mode='valid')<.5
        ys,xs=np.nonzero(c)
        if not len(ys): miss+=1; continue
        # near something: the most crowded of a few places
        idx=random.sample(range(len(ys)),min(60,len(ys))); best=max(idx[:14 if s>40 else 60],key=lambda i:o[max(0,ys[i]-12):ys[i]+m.shape[0]+12,max(0,xs[i]-12):xs[i]+m.shape[1]+12].mean())
        y,x=ys[best],xs[best]; o[y:y+m.shape[0],x:x+m.shape[1]]|=m; out.append([t,int(x+ox)-B,int(y+oy)-B,s,turn,random.choice(cols)]); n+=1; miss=0
with open(ROOT+'/web/data/crowd.js','w') as f: f.write('const FROBE_CROWD = '+json.dumps(out,ensure_ascii=False,separators=(',',':')).replace('],[','],\n[')+';\n')
print(len(out),'words')
