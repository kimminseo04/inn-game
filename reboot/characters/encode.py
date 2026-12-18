"""Encode a thumbnail GIF from the Cycles preview. Requires Pillow."""
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
frames=[]
for k in range(1,193):
    with Image.open(root/'frames'/('%03d.png'%k)) as image:
        frames.append(image.convert('RGB').resize((414,184),Image.Resampling.LANCZOS))
palette=frames[0].quantize(colors=64)
frames=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
output=root/'Motion.gif'
frames[0].save(output,save_all=True,append_images=frames[1:],duration=[40,40,40,50,40,40]*32,loop=0,optimize=True,disposal=1)
with Image.open(output) as check:
    assert check.n_frames==192
    total=0
    for k in range(check.n_frames):
        check.seek(k)
        total+=check.info['duration']
    assert total==8000
    print(check.size,check.n_frames,output.stat().st_size,total)
