"""Surface lofts, material library and vertex weighting."""
import bpy,bmesh
from math import *
from mathutils import Vector as V, Matrix
TAU=2*pi
def rgb(code):
    return tuple((int(code[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)

def mat(code):
    if code in bpy.data.materials:return bpy.data.materials[code]
    m=bpy.data.materials.new(code)
    m.use_nodes=True
    c=rgb(code[:6])
    m.diffuse_color=c
    tree=m.node_tree
    p=tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=c
    mode=code[6:]
    p.inputs['Roughness'].default_value={'m':.39,'g':.19,'h':.52,'s':.5,'w':.15}.get(mode,.67)
    if mode=='h':p.inputs['Specular IOR Level'].default_value=.235
    if mode=='m':p.inputs['Metallic'].default_value=.79
    if mode=='e':
        p.inputs['Emission Color'].default_value=c
        p.inputs['Emission Strength'].default_value=3.8
    if mode=='s':p.inputs['Subsurface Weight'].default_value=.045
    if mode in ('c','w','m','h'):
        nodes=tree.nodes
        a=nodes.new('ShaderNodeTexNoise')
        a.location=(-630,0)
        a.inputs['Scale'].default_value={'c':320,'m':130,'w':14,'h':150}[mode]
        b=nodes.new('ShaderNodeBump')
        b.location=(-370,0)
        b.inputs['Strength'].default_value=.28
        b.inputs['Distance'].default_value=.00075 if mode!='w' else .002
        tree.links.new(a.outputs['Fac'],b.inputs['Height'])
        tree.links.new(b.outputs['Normal'],p.inputs['Normal'])
        if mode=='c':
            # Three-dimensional textile coordinates remain attached to the surface.
            p.inputs['Sheen Weight'].default_value=.29
            p.inputs['Sheen Roughness'].default_value=.66
            p.inputs['Specular IOR Level'].default_value=.27
            def connect(src,out,dst,label):tree.links.new(src.outputs[out],dst.inputs[label])
            tex=nodes.new('ShaderNodeTexCoord')
            tex.location=(-1580,120)
            mapping=nodes.new('ShaderNodeMapping');mapping.location=(-1340,140)
            mapping.inputs['Scale'].default_value=(.72,.43,1.39)
            connect(tex,'Generated',mapping,'Vector')
            grain=nodes.new('ShaderNodeTexNoise');grain.location=(-1040,520)
            grain.inputs['Scale'].default_value=54
            grain.inputs['Detail'].default_value=3.6
            grain.inputs['Roughness'].default_value=.74
            connect(mapping,'Vector',grain,'Vector')
            weave=nodes.new('ShaderNodeTexWave');weave.location=(-1040,90)
            weave.wave_type='BANDS';weave.bands_direction='DIAGONAL'
            weave.wave_profile='SIN'
            weave.inputs['Scale'].default_value=228
            weave.inputs['Distortion'].default_value=2.1
            connect(mapping,'Vector',weave,'Vector')
            a.inputs['Scale'].default_value=448
            connect(mapping,'Vector',a,'Vector')
            def combine(x,y,v,pos):
                m=nodes.new('ShaderNodeMixRGB');m.location=pos;m.inputs[0].default_value=v
                connect(x,0,m,1);connect(y,0,m,2)
                return m
            micro=combine(a,weave,.37,(-514,-245))
            blend=combine(grain,micro,.58,(-495,524))
            ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-267,561)
            for el,factor,at in zip(ramp.color_ramp.elements,[.32,1.42],[.24,.74]):
                el.position=at;el.color=tuple(min(1,x*factor) for x in c[:3])+(1,)
            connect(blend,0,ramp,'Fac')
            connect(ramp,'Color',p,'Base Color')
            connect(micro,0,b,'Height')
            b.inputs['Strength'].default_value=.39
            b.inputs['Distance'].default_value=.00039
    return m

def mixbone(pairs,z):
    a=pairs[0]
    for b in pairs[1:]:
        if z<b[0]:
            f=min(1,max(0,(z-a[0])/(b[0]-a[0])))
            if a[1]==b[1]:return a[1]
            return {a[1]:1-f,b[1]:f}
        a=b
    return a[1]
def trunk(z):
    return mixbone([(95,'Pelvis'),(105,'Spine'),(116,'Spine2'),(130,'Chest'),(139,'Chest'),(144,'Neck'),(150,'Head')],z)

class Mesh:
    def __init__(self):
        self.v=[]; self.w=[]; self.f=[]; self.ids=[]; self.mats=[]
    def grid(self,rows,material,bone,caps=True,loop=True):
        if material not in self.mats:self.mats.append(material)
        mid=self.mats.index(material)
        start=len(self.v)
        n=len(rows[0])
        def face(v):self.f.append(v); self.ids.append(mid)
        for i,row in enumerate(rows):
            a=len(self.v)
            for j,v in enumerate(row):
                self.v.append(v)
                self.w.append(bone(v[2]) if callable(bone) else bone)
                if i and (loop or j<n-1):
                    k=a+(j+1)%n
                    face((a+j-n,k-n,k,a+j))
        if caps:
            face(list(reversed(range(start,start+n))))
            face(list(range(a,a+n)))
    def loft(self,profiles,m,b,n=32,fold=0,fn=None):
        rows=[]
        for z,x,y,rx,ry in profiles:
            row=[]
            for j in range(n):
                a=j*TAU/n
                f=1+fold*(.6*sin(9*a+z*.11)+.4*sin(13*a-z*.07))
                v=(x+rx*sin(a)*f,y-ry*cos(a)*f,z)
                row.append(fn(v,a) if fn else v)
            rows.append(row)
        self.grid(rows,m,b)
    def oval(self,o,r,m,b,n=14,k=9,tilt=0):
        M=Matrix.Rotation(tilt,3,'Y')
        rows=[]
        for i in range(k+1):
            u=pi*((i+.01)/(k+.02)-.5)
            rows.append([V(o)+M@V((cos(u)*sin(a)*r[0],-cos(u)*cos(a)*r[1],sin(u)*r[2])) for a in [TAU*j/n for j in range(n)]])
        self.grid(rows,m,b)
    def tube(self,pts,r,m,b,n=9,smooth=1,flat=1):
        pts=list(map(V,pts))
        radii=list(r) if type(r) in (tuple,list) else [r]*len(pts)
        if smooth>1:
            def spline(p,i,t):
                a,x,y,d=p[max(i-1,0)],p[i],p[i+1],p[min(i+2,len(p)-1)]
                return x+.5*t*((y-a)+t*((2*a-5*x+4*y-d)+t*(3*x-a-3*y+d)))
            def expand(p):
                return [spline(p,i,j/smooth) for i in range(len(p)-1) for j in range(smooth)]+[p[-1]]
            pts=expand(pts); radii=expand(radii)
        rows=[]
        normal=None
        for j,(p,rad) in enumerate(zip(pts,radii)):
            d=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
            if normal is None:normal=V((0,1,0)) if abs(d.y)<.95 else V((1,0,0))
            side=d.cross(normal).normalized()
            normal=side.cross(d).normalized()
            rows.append([p+max(.007,rad)*(cos(i*TAU/n)*side+sin(i*TAU/n)*normal*flat) for i in range(n)])
        self.grid(rows,m,b)
    def ribbon(self,points,w,m,b):
        rows=[]
        for i,p in enumerate(points):
            d=V(points[min(i+1,len(points)-1)])-V(points[max(0,i-1)])
            side=V((-d.z,0,d.x)).normalized()
            rows.append([V(p)+side*(j*w)+V((0,-.14*(1-j*j),0)) for j in [-1,-.82,0,.82,1]])
        self.grid(rows,m,b,False,False)
    def box(self,o,r,m,b,tilt=0):
        M=Matrix.Rotation(tilt,3,'Y')
        self.grid([[V(o)+M@V((x*r[0],y*r[1],z*r[2])) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]] for z in [-1,1]],m,b)
    def finish(self,name,scale,rig=None):
        me=bpy.data.meshes.new(name)
        me.from_pydata([V(v)*scale for v in self.v],[],self.f)
        for m in self.mats:me.materials.append(mat(m))
        me.polygons.foreach_set('material_index',self.ids)
        bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        for f in bm.faces:f.smooth=len(f.verts)==4 and max(e.calc_face_angle(0) for e in f.edges)<1.47
        bm.to_mesh(me);bm.free()
        me.update()
        ob=bpy.data.objects.new(name,me)
        bpy.context.collection.objects.link(ob)
        if rig:
            groups={}
            for i,w in enumerate(self.w):
                for bone,amount in ({w:1} if isinstance(w,str) else w).items():
                    if amount>0:groups.setdefault((bone,round(amount,6)),[]).append(i)
            for (bone,amount),ids in groups.items():
                assert bone in rig.data.bones,bone
                g=ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
                g.add(ids,amount,'REPLACE')
            ob.parent=rig
            mod=ob.modifiers.new('Skin','ARMATURE')
            mod.object=rig
            mod.use_deform_preserve_volume=True
        return ob
