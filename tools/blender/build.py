# Blender(bpy)로 원화 실루엣을 부풀린 3D 인물 모델(.glb)을 만든다. 그림 자체를 텍스처로 써서 그림체를 그대로 유지.
import bpy, numpy as np, sys, os
from PIL import Image
from scipy import ndimage as nd
H={'player':1.6,'sori':1.4,'clerk':1.75,'boat':2.2,'keeper':1.6,'reed':2.0,'petal':1.75,'stone':1.5,'soot':1.35,'fold':1.85,
   'spring':4.5,'summer':4.5,'autumn':4.8,'winter':5.0}
THICK=0.75   # 1이면 원형 단면
src='/tmp/cut/fig'; dst=sys.argv[-1]; os.makedirs(dst,exist_ok=True)
for name,height in H.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    im=Image.open(f'{src}/{name}.png'); W,Hh=im.size
    a=np.asarray(im)[...,3]>127
    step=max(1,Hh//110)
    m=a[::step,::step]; h,w=m.shape
    scale=height/h
    # 줄마다 몸통 단면을 타원으로: 가로 폭에 비례한 두께 (옆에서 봐도 둥근 몸)
    depth=np.zeros((h,w))
    for y in range(h):
        row=m[y]; x=0
        while x<w:
            if not row[x]: x+=1; continue
            a0=x
            while x<w and row[x]: x+=1
            a1=x-1; half=(a1-a0)/2.0; cx=(a0+a1)/2.0
            xs=np.arange(a0,a1+1)
            depth[y,a0:a1+1]=2*THICK*np.sqrt(np.maximum(half**2-(xs-cx)**2,0))*scale
    dist=nd.distance_transform_edt(np.pad(m,1))[1:-1,1:-1]
    depth=np.minimum(depth,2*(dist-1)*scale)   # 위아래 가장자리도 얇게 닫는다
    idx=-np.ones((2,h,w),int); verts=[]; uvs={}
    for side,s in enumerate([1,-1]):
        for y in range(h):
            for x in range(w):
                if m[y,x]:
                    idx[side,y,x]=len(verts)
                    verts.append(((x-w/2)*scale, s*depth[y,x]*0.5, (h-y)*scale))
    faces=[];fuv=[]
    for side in range(2):
        for y in range(h-1):
            for x in range(w-1):
                q=[idx[side,y,x],idx[side,y,x+1],idx[side,y+1,x+1],idx[side,y+1,x]]
                if min(q)<0: continue
                if side==1: q=q[::-1]
                faces.append(q)
                c=[(x,y),(x+1,y),(x+1,y+1),(x,y+1)]
                if side==1: c=c[::-1]
                fuv.append([((cx+0.5)/w,1-(cy+0.5)/h) for cx,cy in c])
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    uv=me.uv_layers.new()
    for poly,fu in zip(me.polygons,fuv):
        for li,u in zip(poly.loop_indices,fu): uv.data[li].uv=u
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    # 앞뒤 가장자리를 붙인다
    bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=scale*0.05)
    bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.bridge_edge_loops() if False else None
    bpy.ops.object.mode_set(mode='OBJECT')
    sm=ob.modifiers.new('s','SMOOTH'); sm.iterations=2; sm.factor=0.5
    bpy.ops.object.modifier_apply(modifier='s')
    bpy.ops.object.shade_smooth()
    mat=bpy.data.materials.new(name); mat.use_nodes=True
    bsdf=mat.node_tree.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value=1.0
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=bpy.data.images.load(f'{src}/{name}.png')
    mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    mat.node_tree.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
    mat.blend_method='CLIP' if hasattr(mat,'blend_method') else None
    me.materials.append(mat)
    bpy.ops.export_scene.gltf(filepath=f'{dst}/{name}.glb',export_format='GLB',use_selection=False)
    print(name,len(verts),len(faces))
