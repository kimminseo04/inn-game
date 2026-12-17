import numpy as np, json, sys
sys.path.insert(0,'/tmp/cut')
from seg import mask
from PIL import Image
from scipy import ndimage as nd
THR={'cast-guests':30}
CLIP={'petal':[(470,314,1774,887)],'stone':[(0,0,445,887),(0,0,540,430)],'soot':[(0,0,1774,262)]}
SETS={
 'cast-main':[('player',0,330),('sori',330,600),('clerk',600,950),('boat',950,1400),('keeper',1400,1774)],
 'cast-guests':[('reed',0,190),('petal',190,620),('stone',440,1120),('soot',1150,1430),('fold',1440,1774)],
 'season-spirits':[('spring',0,430),('summer',450,900),('autumn',900,1390),('winter',1440,1774)],
}
out='/tmp/cut/fig'; import os; os.makedirs(out,exist_ok=True)
for f,figs in SETS.items():
    a,m=mask(f'/home/user/inn-game/docs/art/{f}.png',THR.get(f,30))
    for name,x0,x1 in figs:
        mm=np.zeros_like(m); mm[:,x0:x1]=m[:,x0:x1]
        for (rx0,ry0,rx1,ry1) in CLIP.get(name,[]):
            mm[ry0:ry1,rx0:rx1]=False
        mm=nd.binary_erosion(mm,iterations=3)
        lab,n=nd.label(mm)
        sizes=nd.sum(mm,lab,range(1,n+1)); mm=lab==(np.argmax(sizes)+1)
        mm=nd.binary_fill_holes(nd.binary_closing(mm,iterations=3))
        ys,xs=np.where(mm); y0,y1,xa,xb=ys.min(),ys.max()+1,xs.min(),xs.max()+1
        rgba=np.dstack([a[y0:y1,xa:xb],mm[y0:y1,xa:xb]*255]).astype(np.uint8)
        Image.fromarray(rgba,'RGBA').save(f'{out}/{name}.png')
        print(name,rgba.shape)
