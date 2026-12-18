"""Render the game's static architecture. Run node room.cjs first."""
import bpy,json,math
from mathutils import Vector,Euler
from pathlib import Path
root=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=10;sc.cycles.max_bounces=3;sc.cycles.use_denoising=True
sc.render.resolution_x=1440;sc.render.resolution_y=840;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=94
sc.world=bpy.data.worlds.new('Dusk');sc.world.color=(.08,.12,.17)
sc.view_settings.look='AgX - Medium High Contrast'
materials={}
def material(c):
 if c in materials:return materials[c]
 m=bpy.data.materials.new(c);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 rgb=tuple((int(c[-6:][i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
 p.inputs['Base Color'].default_value=rgb
 p.inputs['Roughness'].default_value=.37
 if c=='#bc8746':p.inputs['Metallic'].default_value=.6
 if c[0]=='!' or c=='#e7c492':
  p.inputs['Emission Color'].default_value=rgb
  p.inputs['Emission Strength'].default_value=6 if c[0]=='!' else .48
 materials[c]=m
 return m
verts=[];faces=[];ids=[]
for o in json.loads((root/'room.json').read_text(encoding='utf8')):
 x,y,z,w,h,d=[o[k] for k in 'xyzwhd']
 material(o['c']);idx=list(materials).index(o['c'])
 a=o['rotation'];r=Euler((a['x'],-a['z'],a['y'])).to_matrix()
 profile=[(math.cos(i*math.pi/12),math.sin(i*math.pi/12)) for i in range(24)] if o['cyl'] else [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]
 n=len(profile);b=len(verts)
 for t in [-.5,.5]:
  for u,v in profile:verts.append(Vector((x,-z,y))+r@Vector((u*w,v*d,t*h)))
 faces.extend([tuple(reversed(range(b,b+n))),tuple(range(b+n,b+2*n))])
 for i in range(n):
  j=(i+1)%n;faces.append((b+i,b+j,b+j+n,b+i+n))
 ids.extend([idx]*(2+n))
me=bpy.data.meshes.new('Hall');me.from_pydata(verts,[],faces)
for m in materials.values():me.materials.append(m)
me.polygons.foreach_set('material_index',ids)
ob=bpy.data.objects.new('Hall',me);sc.collection.objects.link(ob)
mod=ob.modifiers.new('Edges','BEVEL');mod.width=.008;mod.segments=2;mod.use_clamp_overlap=False
def light(pos,p,c,size=1):
 bpy.ops.object.light_add(type='POINT', location=pos);l=bpy.context.object.data;l.energy=p;l.color=c;l.shadow_soft_size=size
for s in [-1,1]:
 for z in [-7,-3,1,5]:
  light((2.5*s,-z,2.36),66,(1,.45,.15),.5)
  light((6.55*s,-z,2.1),95,(1,.65,.35),.9)
 light((5*s,-2,2.6),220,(.27,.61,1),1.5)
light((0,6,2.4),280,(.31,.64,1),1.1)
light((-6,-1,1.1),90,(.26,1,.96))
bpy.ops.object.camera_add(location=(.8,-7.65,1.57));cam=bpy.context.object;sc.camera=cam
cam.data.lens=19;cam.rotation_euler=(Vector((-.7,2.7,1.51))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=str(root/'Hall.jpg')
bpy.ops.render.render(write_still=True)
