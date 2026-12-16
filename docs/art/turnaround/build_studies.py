"""Run python build_studies.py with Pillow and numpy. Outputs Z-up metres."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
HEIGHT = dict(clerk=1.75, boat=2.2, keeper=1.6, reed=2, petal=1.75,
              stone=1.5, soot=1.35, fold=1.85, spring=4.5, summer=4.5,
              autumn=4.8, winter=5)
N = 96


def silhouette(name, view):
    path = ROOT / f'{name}_{view}.png'
    with Image.open(path) as im:
        a = np.asarray(im.convert('RGB'))
    mask = a.min(axis=2) < 225
    rows, cols = [np.flatnonzero(mask.sum(axis=i) >= 3) for i in (1, 0)]
    x, y, right, bottom = map(int, (cols[0], rows[0], cols[-1]+1, rows[-1]+1))
    scale = HEIGHT[name] / (bottom-y)
    frame = [path.name, a.shape[1]*scale, a.shape[0]*scale,
             (a.shape[1]-x-right)*scale/2, (bottom-a.shape[0]/2)*scale]
    crop = Image.fromarray(mask[y:bottom, x:right].astype('uint8')*255)
    width = max(2, round(N*crop.width/crop.height))
    small = crop.resize((width, N), Image.Resampling.BOX)
    closed = small.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    return np.asarray(closed)[::-1].T > 90, frame


def build(name):
    front, side, back = [silhouette(name, v) for v in ('front','side','back')]
    # Back view is mirrored into world X. Allow for small pose differences.
    f, b = front[0], back[0][::-1]
    w = max(len(f), len(b))
    def center(m):
        d = w-len(m)
        return np.pad(m, ((d//2, d-d//2), (0,0)))
    f, b = center(f), center(b)
    near = np.asarray(Image.fromarray(b.astype('uint8')).filter(ImageFilter.MaxFilter(7)))
    outline = f & (near.astype(bool) | ~b.any(axis=0))
    volume = outline[:,None,:] & side[0][None,:,:]
    padded = np.pad(volume, 1)
    faces = []
    eye = np.eye(3, dtype=int)
    for axis in range(3):
        u, v = eye[(axis+1)%3], eye[(axis+2)%3]
        for sign in (-1, 1):
            cells = np.argwhere(padded & ~np.roll(padded, -sign, axis=axis))-1
            p = cells + (sign > 0)*eye[axis]
            quad = np.stack([p,p+u,p+u+v,p+v], axis=1)
            faces.append(quad[:,::sign])
    pts, ids = np.unique(np.concatenate(faces).reshape(-1,3), axis=0, return_inverse=True)
    faces = ids.reshape(-1,4)
    xyz = pts.astype(float)
    edges = np.stack([faces.ravel(),np.roll(faces,1,axis=1).ravel()],axis=1)
    src, dst = edges.T
    for _ in range(3):
        sums = np.zeros_like(xyz)
        np.add.at(sums, src, xyz[dst])
        xyz = .5*(xyz+sums/np.bincount(src)[:,None])
    xyz -= [w/2,volume.shape[1]/2,xyz[:,2].min()]
    xyz *= HEIGHT[name]/xyz[:,2].max()
    assert np.isfinite(xyz).all() and len(faces)>100
    with (ROOT/'studies'/f'{name}.obj').open('w',encoding='ascii') as out:
        np.savetxt(out,xyz,fmt='v %.6f %.6f %.6f')
        np.savetxt(out,faces+1,fmt='f %d %d %d %d')
    print(name,len(faces),np.round(np.ptp(xyz,axis=0),2))
    return [front[1],side[1],back[1]]


if __name__ == '__main__':
    (ROOT/'studies').mkdir(exist_ok=True)
    frames = {name:build(name) for name in HEIGHT}
    (ROOT/'studies'/'frames.json').write_text(json.dumps(frames,indent=2),encoding='utf8')
