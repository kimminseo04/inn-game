# Blender(bpy): 5~9호실 소품을 원화(rooms-six-colors.png) 조각을 텍스처로 입혀 만든다. 좌표는 Godot 기준(x 동, y 위, z 남), 방 중심 기준 m.
import bpy, math, sys, os
from PIL import Image
ART='/home/user/inn-game/docs/art/rooms-six-colors.png'; T='/tmp/rooms/tex'; dst=sys.argv[-1]; os.makedirs(dst,exist_ok=True)
art=Image.open(ART).convert('RGB'); PW,PH=836,313
def crop(panel,box,name):
    ox,oy=(panel%2)*PW,(panel//2)*PH
    p=f'{T}/{name}.png'
    art.crop((ox+box[0],oy+box[1],ox+box[2],oy+box[3])).save(p); return p
mats={}
def mat(path):
    if path in mats: return mats[path]
    m=bpy.data.materials.new(os.path.basename(path)); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=1.0
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path)
    m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color']); mats[path]=m; return m
def G(x,y,z): return (x,-z,y)   # Godot -> Blender
def mesh(name,verts,faces,uvs,mlist,fm):
    me=bpy.data.meshes.new(name); me.from_pydata([G(*v) for v in verts],[],faces); me.update()
    uv=me.uv_layers.new()
    for poly,fu in zip(me.polygons,uvs):
        for li,u in zip(poly.loop_indices,fu): uv.data[li].uv=u
    for m in mlist: me.materials.append(mat(m))
    for poly,i in zip(me.polygons,fm): poly.material_index=i
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob); return ob
Q=[(0,0),(1,0),(1,1),(0,1)]
def box(name,c,s,top,side=None,bottom=None):
    side=side or top; x,y,z=c; a,b,d=s[0]/2,s[1]/2,s[2]/2
    v=[(x-a,y-b,z+d),(x+a,y-b,z+d),(x+a,y+b,z+d),(x-a,y+b,z+d),(x-a,y-b,z-d),(x+a,y-b,z-d),(x+a,y+b,z-d),(x-a,y+b,z-d)]
    f=[(3,2,6,7),(0,1,2,3),(1,5,6,2),(5,4,7,6),(4,0,3,7),(4,5,1,0)]  # top, south, east, north, west, bottom
    return mesh(name,v,f,[Q]*6,[top,side],[0,1,1,1,1,1])
def cyl(name,c,r,h,top,side,n=24):
    x,y,z=c; v=[];f=[];uv=[];fm=[]
    for i in range(n):
        a=2*math.pi*i/n; v+= [(x+r*math.cos(a),y,z+r*math.sin(a)),(x+r*math.cos(a),y+h,z+r*math.sin(a))]
    for i in range(n):
        j=(i+1)%n; f.append((2*i,2*j,2*j+1,2*i+1)); uv.append([(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)]); fm.append(1)
    f.append(tuple(2*i+1 for i in range(n))[::-1]); uv.append([(0.5+0.5*math.cos(2*math.pi*i/n),0.5+0.5*math.sin(2*math.pi*i/n)) for i in range(n)][::-1]); fm.append(0)
    return mesh(name,v,f,uv,[top,side],fm)
def plane(name,c,w,h,tex,facing='S'):
    x,y,z=c; a,b=w/2,h/2
    if facing=='S': v=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)]
    elif facing=='E': v=[(x,y-b,z+a),(x,y-b,z-a),(x,y+b,z-a),(x,y+b,z+a)]
    elif facing=='W': v=[(x,y-b,z-a),(x,y-b,z+a),(x,y+b,z+a),(x,y+b,z-a)]
    else: v=[(x-a,y,z+b),(x+a,y,z+b),(x+a,y,z-b),(x-a,y,z-b)]  # 'U' floor
    return mesh(name,v,[(0,1,2,3)],[Q],[tex],[0])
def wood(): return crop(4,(420,250,560,300),'wood')
ROOMS={}
def room5():
    tat=crop(1,(20,255,330,300),'tatami'); wick=crop(1,(350,205,510,265),'wicker'); wtop=crop(1,(380,190,480,215),'wicker_top')
    cush=crop(1,(230,220,340,250),'cushion'); chest=crop(1,(655,160,820,220),'chest'); hang=crop(1,(655,12,730,110),'hanging')
    plane('tatami',(0,0.01,0),5.8,5.8,tat,'U')
    cyl('wicker_table',(-1.2,0,-0.6),0.55,0.45,wtop,wick)
    for i,(x,z) in enumerate([(-2.3,-0.6),(-0.1,-0.6),(-1.2,0.5)]): box(f'cushion{i}',(x,0.08,z),(0.75,0.16,0.75),cush)
    box('chest',(1.6,0.4,-2.6),(1.6,0.8,0.6),chest)
    plane('hanging',(0.2,1.9,-2.88),0.8,1.1,hang,'S')
def room6():
    fl=[crop(2,(225,25,495,75),'flowers_red'),crop(2,(490,20,620,50),'flowers_white'),crop(2,(440,110,580,140),'flowers_pink'),crop(2,(555,80,700,110),'flowers_gold')]
    rim=crop(2,(210,80,500,115),'basket'); floor=crop(2,(380,250,640,300),'stonefloor'); cloth=crop(2,(680,180,800,260),'cloths')
    plane('floor',(0,0.01,0),5.8,5.8,floor,'U')
    for i,(x,z,r) in enumerate([(-1.4,-1.2,0.75),(0.4,-1.6,0.6),(1.6,-0.6,0.55),(-0.8,0.9,0.6),(1.4,1.2,0.5)]):
        cyl(f'basket{i}',(x,2.0,z),r,0.14,fl[i%4],rim)
        for k in range(4):
            a=k*math.pi/2+0.4; box(f'rope{i}{k}',(x+r*0.6*math.cos(a)/2,2.6,z+r*0.6*math.sin(a)/2),(0.02,1.2,0.02),rim)
    plane('cloths',(-2.88,1.0,-1.6),1.4,1.6,cloth,'E')
def room7():
    quilt=crop(3,(560,190,820,300),'quilt'); pillow=crop(3,(200,100,330,135),'pillow')
    robe1=crop(3,(210,122,448,265),'robe_purple'); robe2=crop(3,(456,128,698,275),'robe_orange'); win=crop(3,(345,0,690,118),'window')
    box('bed',(0,0.25,-1.6),(3.0,0.5,2.2),quilt,crop(3,(0,200,200,300),'bedside'))
    box('pillow',(0,0.58,-2.45),(2.6,0.16,0.4),pillow)
    box('robe_purple',(-0.7,0.54,-1.5),(1.1,0.08,0.8),robe1)
    box('robe_orange',(0.7,0.54,-1.5),(1.1,0.08,0.8),robe2)
    plane('window',(0,1.9,-2.88),1.8,0.62,win,'S')
def room8():
    stone=crop(4,(300,0,700,110),'stonewall'); bedwood=crop(4,(390,95,600,140),'bedwood'); cover=crop(4,(540,150,800,215),'cover')
    towel=crop(4,(90,145,330,265),'towels'); pil=crop(4,(120,85,300,145),'stonepillow')
    plane('stonewall',(0,1.6,-2.88),5.6,3.2,stone,'S')
    box('bed',(0.4,0.3,-1.6),(2.4,0.6,2.0),cover,bedwood)
    plane('headboard',(0.4,1.05,-2.62),2.4,0.9,bedwood,'S')
    box('towels',(-1.9,0.35,-2.4),(0.9,0.7,0.6),towel)
    box('stonepillow',(-1.9,0.85,-2.4),(0.8,0.3,0.45),pil)
def room9():
    patch=crop(5,(160,0,520,190),'patchwork'); paper=crop(5,(200,245,640,313),'papers'); chest=crop(5,(550,140,790,275),'toolbox'); yarn=crop(5,(0,30,140,190),'yarnshelf')
    plane('patchwork',(0,1.7,-2.88),4.0,2.1,patch,'S')
    box('worktable',(0.6,0.4,0.6),(2.6,0.8,1.1),paper,wood())
    box('toolbox',(2.2,0.35,-2.4),(1.0,0.7,0.6),chest)
    plane('yarnshelf',(2.88,1.2,-1.2),1.2,1.4,yarn,'W')
for name,fn in [('room5',room5),('room6',room6),('room7',room7),('room8',room8),('room9',room9)]:
    bpy.ops.wm.read_factory_settings(use_empty=True); mats.clear(); fn()
    bpy.ops.export_scene.gltf(filepath=f'{dst}/{name}.glb',export_format='GLB')
    print('ok',name)
