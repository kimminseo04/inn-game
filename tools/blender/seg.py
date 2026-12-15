import numpy as np, sys
from PIL import Image
from scipy import ndimage as nd
def bgmodel(a):
    h,w,_=a.shape
    ys,xs=np.mgrid[0:h,0:w]
    m=np.zeros((h,w),bool); b=12
    m[:b,:]=m[-b:,:]=m[:,:b]=m[:,-b:]=True
    X=np.stack([np.ones(m.sum()),xs[m]/w,ys[m]/h,(xs[m]/w)**2,(ys[m]/h)**2,xs[m]*ys[m]/w/h],1)
    out=np.zeros_like(a,dtype=float)
    F=np.stack([np.ones(h*w),xs.ravel()/w,ys.ravel()/h,(xs.ravel()/w)**2,(ys.ravel()/h)**2,(xs*ys).ravel()/w/h],1)
    for c in range(3):
        coef,*_=np.linalg.lstsq(X,a[...,c][m],rcond=None)
        out[...,c]=(F@coef).reshape(h,w)
    return out
def mask(path,thr):
    a=np.asarray(Image.open(path).convert('RGB')).astype(float)
    bg=bgmodel(a)
    d=np.sqrt(((a-bg)**2).sum(-1))
    d=nd.gaussian_filter(d,1.2)
    fg=d>thr
    # background = similar AND connected to border
    lab,n=nd.label(~fg)
    border=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    bgm=np.isin(lab,list(border))
    m=~bgm
    m=nd.binary_opening(m,iterations=2)
    m=nd.binary_fill_holes(m)
    lab,n=nd.label(m); sizes=nd.sum(m,lab,range(1,n+1))
    keep=[i+1 for i,s in enumerate(sizes) if s>3000]
    return a,np.isin(lab,keep)
if __name__=='__main__':
    f,thr=sys.argv[1],float(sys.argv[2])
    a,m=mask(f'/home/user/inn-game/docs/art/{f}.png',thr)
    vis=a.copy(); vis[~m]=vis[~m]*0.2+np.array([0,80,0])
    Image.fromarray(vis.astype(np.uint8)).resize((887,443)).save(f'/tmp/cut/{f}-m.jpg')
