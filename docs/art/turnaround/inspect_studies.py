"""After build_studies.py run blender --factory-startup --python inspect_studies.py -- clerk"""
import sys
import json
from pathlib import Path
from math import pi
import bpy

root = Path(__file__).resolve().parent
folder = root / 'studies'
name = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'clerk'
frames = json.loads((folder/'frames.json').read_text(encoding='utf8'))[name]
vertices, faces = [], []
for line in (folder/(name+'.obj')).read_text().splitlines():
    tag, *values = line.split()
    if tag == 'v':
        vertices.append(tuple(map(float, values)))
    elif tag == 'f':
        faces.append(tuple(int(i)-1 for i in values))

scene = bpy.data.scenes.new('Study '+name)
bpy.context.window.scene = scene
scene.unit_settings.system = 'METRIC'
mesh = bpy.data.meshes.new(name)
mesh.from_pydata(vertices, [], faces)
mesh.update()
model = bpy.data.objects.new(name, mesh)
scene.collection.objects.link(model)
for frame, angle in zip(frames, (0, pi/2, pi)):
    filename, width, height, shift, z = frame
    ref = bpy.data.objects.new(filename, None)
    scene.collection.objects.link(ref)
    ref.empty_display_type = 'IMAGE'
    ref.data = bpy.data.images.load(str(root/filename), check_existing=True)
    ref.empty_display_size = max(width,height)
    ref.rotation_euler = (pi/2, 0, angle)
    ref.location = [(shift,0,z),(0,shift,z),(-shift,0,z)][frames.index(frame)]
    ref.empty_image_depth = 'FRONT'
    ref.use_empty_image_alpha = True
    ref.color = (1,1,1,.38)
    ref.show_empty_image_perspective = False
    ref.show_empty_image_only_axis_aligned = True
    ref.empty_image_side = 'FRONT'
    ref.hide_select = True
bpy.context.view_layer.objects.active = model
model.select_set(True)
