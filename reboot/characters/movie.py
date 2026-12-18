"""Encode the exact 192 Cycles frames as a silent H.264 movie in Blender."""
import bpy,sys
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
r=sc.render
r.fps=24
r.resolution_percentage=100
r.resolution_x=864
r.resolution_y=384
sc.view_settings.view_transform='Standard'
r.image_settings.media_type='VIDEO'
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4'
r.ffmpeg.codec='H264'
r.ffmpeg.constant_rate_factor='HIGH'
r.ffmpeg.ffmpeg_preset='GOOD'
r.ffmpeg.audio_codec='NONE'
r.use_file_extension=False
r.use_sequencer=True
sample='sample' in sys.argv
count=6 if sample else 192
sc.frame_start=1
sc.frame_end=count
ed=sc.sequence_editor_create()
strip=ed.strips.new_image(name='Rendered frames',filepath=str(root/'frames'/'001.png'),channel=1,frame_start=1)
for k in range(2,count+1):
    path=root/'frames'/('%03d.png'%k)
    assert path.exists()
    strip.elements.append(path.name)
strip.frame_final_duration=count
r.filepath=str(root/('sample.mp4' if sample else 'Motion.mp4'))
bpy.ops.render.render(animation=True)
print('RESULT',r.filepath,flush=True)
