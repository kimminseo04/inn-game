"""Encode the unmodified Blender frames as a looping preview. Requires Pillow."""
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
frames=[Image.open(root/'frames'/('%03d.png'%f)).convert('RGB') for f in range(1,193,3)]
palette=frames[0].quantize(colors=80)
frames=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
output=root/'Motion.gif'
frames[0].save(output,save_all=True,append_images=frames[1:],duration=[120,130]*32,loop=0,optimize=True,disposal=1)
with Image.open(output) as check:
    assert check.n_frames==64
    print(check.size,check.n_frames,output.stat().st_size)
