"""Comb layered locks along a scalp part. Blender adds tapered hair curves above the game mesh."""
from form import *
import random
from array import array

def shade(c,f):
    return ''.join('%02x'%min(255,int(int(c[j:j+2],16)*f)) for j in (0,2,4))+'h'

def strand_material(tone):
    name='Strands '+tone
    if name in bpy.data.materials:return bpy.data.materials[name]
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    tree=mat.node_tree
    sh=tree.nodes.new('ShaderNodeBsdfHairPrincipled')
    sh.parametrization='COLOR'
    sh.inputs['Color'].default_value=rgb(tone)
    sh.inputs['Roughness'].default_value=.43
    if 'Radial Roughness' in sh.inputs:sh.inputs['Radial Roughness'].default_value=.52
    if 'Random Roughness' in sh.inputs:sh.inputs['Random Roughness'].default_value=.17
    sh.location=(0,100)
    tree.links.new(sh.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    return mat

def groom(g,rig,i,W,hair,scale):
    rng=random.Random(9217+53*i);rand=rng.uniform
    hair=['281c19','492927','1d171c','ada794','28201d','46212c'][i]+'h' if i<6 else hair
    H='Head'
    shades=[shade(hair,f) for f in [.69,.86,1.,1.19,1.39]]
    points=array('f');radii=array('f');counts=[]
    # A catmull-rom spine, transported width and depth axes and local taper per lock.
    def lock(path,rs,aspect=.62,density=65,axis=(0,1,0),n=6,steps=2,tip=.025):
        path=[V((x*W,y,z)) for x,y,z in path]
        def smooth(p):
            vals=[]
            for k,(x,y) in enumerate(zip(p,p[1:])):
                a=p[max(k-1,0)];d=p[min(k+2,len(p)-1)]
                for q in range(steps):
                    t=q/steps
                    vals.append(x+.5*t*(y-a+t*(2*a-5*x+4*y-d+t*(3*x-a-3*y+d))))
            return vals+[p[-1]]
        path=smooth(path);rs=smooth(rs)
        normal=V(axis);data=[];rows=[]
        for k,(p,r) in enumerate(zip(path,rs)):
            d=(path[min(k+1,len(path)-1)]-path[max(0,k-1)]).normalized()
            if abs(d.dot(normal))>.98:normal=d.orthogonal().normalized()
            across=normal.cross(d).normalized()
            normal=d.cross(across).normalized()
            t=k/(len(path)-1);r=max(tip,r)
            u=across*r;v=normal*r*aspect
            data.append((t,p,u,v,normal,across))
            rows.append([p+u*cos(j*TAU/n)+v*sin(j*TAU/n) for j in range(n)])
        g.grid(rows,shades[rng.choice([0,1,1,2,2,3])],H)
        for j in range(density):
            a=rand(0,TAU);twist=rand(-.42,.42)
            halo=rng.random()<.046
            out=rand(1.02,1.21) if not halo else rand(1.16,1.48)
            kink=rand(.018,.096) if not halo else rand(.18,.56)
            thickness=rand(.008,.019) if not halo else rand(.004,.012)
            phase=rand(0,TAU);curl=rand(-.45,.45)
            cut=rand(-1.05,1.12)
            line=[]
            for t,p,u,v,z,x in data:
                angle=a+twist*t
                off=sin(pi*t)**.58*kink
                q=p+out*(u*cos(angle)+v*sin(angle))+off*(z*sin(9*t+phase)+x*cos(10*t+phase))+t**3*(x*curl+V((0,0,cut)))
                points.extend(q*scale)
                radii.append(scale*thickness*(.065+.935*(1-t**2.4)))
                if j==0:line.append(q)
            counts.append(len(data))
            if j==0:
                g.tube(line,[.044*(1-t**2)+.008 for t,*_ in data],shades[4],H,3)
    # The hairline follows the temples and nape instead of ending at a horizontal ledge.
    def cap(v,a):
        x,y,t=v
        bottom=2.53-1.45*max(0,cos(a))**.67
        p=.016+t*bottom
        return (W*9.63*sin(a)*sin(p),.62-11.04*cos(a)*sin(p),158.83+12.42*cos(p))
    g.loft([(k/14,0,0,1,1) for k in range(15)],shades[0],H,40,0,cap)
    part=[-1.65,.45,0,-.68,-2,1.85][i] if i<6 else .5
    pinned=i in [0,2,5,10,11,14]
    long=i in (3,5,9,15)
    # Crown sweep, combed from the part to the temples and rear hairline.
    for s in (-1,1):
        for j in range(15):
            v=j/14
            start=-8.95+v*15
            lift=rand(-.17,.28)
            def pt(t):
                a=t*(1.64+.39*v)
                y=start*cos(t*1.1)+4.8*t+1.2*v*t
                f=sqrt(max(.1,1-((y-.55)/12.5)**2))
                return (part*(1-t)+s*(.25+9.63*sin(a)*f),y,158.86+(13+lift)*cos(a)*f)
            ps=[pt(k/6) for k in range(7)]
            if pinned:
                ps[-2]=(s*(9.7-v*2),.7+v*7.3,159+v*3)
                ps[-1]=(s*(8.6-v*2.7),6+5*v,157+6*v)
            lock(ps,[.47,1.24,1.39,1.36,1.44,1.28,.08],.51,60,(0,0,1))
        # Tendrils curve around the mask instead of crossing its eyes.
        for j in range(6):
            v=j/5; b=rand(-.26,.26)
            end=rand(138,151) if not long else rand(126,144)
            if i==4:end=rand(148,155)
            x=part+s*(.23+v*.9)
            ps=[(x,-6.9+v*3,168.9+v*2.2),
                (part+s*(2.5+v*2),-9.98+v*2.85,167.38+v*1.81+b),
                (s*(5.9+v*1.84),-10.05+v*3.35,164.1+v*1.24+b),
                (s*(8.65+v*.94),-7.88+v*3.26,159.27+b),
                (s*(9.42+v*.83),-6.23+v*3.1,154.83+b)]
            if j in [0,2,4] and i!=4:
                ps += [(s*(8.6+v*2),-7.33+v*2.9,(end+155)*.5),(s*(8.74+v*1.87+b),-9.34-v*1.1,end+1),(s*(8.8+v*1.9+b),-10.72-v*1.2,end-1.72)]
                lock(ps,[.26,1.08,1.01,.72,.57,.34,.17,.012],.55,71,steps=3)
            else:
                ps+=[(s*8.9,-2+v,151+b)]
                lock(ps,[.33,1.43,1.4,1.2,.92,.016],.63,64)
        # Fine wisps around the brow and cheek.
        for j in range(4):
            q=rand(-1.3,1.2)
            lock([(part,-7,168),(s*4,-10.9,165.95+q),(s*(7+q*.56),-10.6,162+q),(s*(8+q*.5),-9.2,158+q),(s*(8.5+q*.32),-8.8,152+q*3)],[.09,.16,.14,.095,.01],.65,17,n=4,steps=3)
        for j in range(4):
            u=j/3
            lock([(s*5,-6,167),(s*8.2,-5.8+u,164),(s*(9.7+u*.4),-4.2+u*2.9,159.5),(s*9.53,-2+3*u,154),(s*8.6,2+2*u,150),(s*6,6+u,149.5)],[.4,1.15,1.6,1.2,.83,.06],.65,45,(s,0,0))
    # Nape layers of different lengths, with a rolling silhouette.
    for j in range(23):
        a=(j-11)*.139
        x,y=sin(a),cos(a)
        z=rand(148,153) if pinned else rand(137,144) if i!=4 else rand(145,150)
        if long:z=rand(114,134) if abs(x)<.88 else rand(125,139)
        wave=rand(-.95,.95)
        p=[(3*x,6+1.5*y,168.43),(7.43*x,1.65+8.2*y,166.85),(9.68*x,1.76+10.45*y,160.6),(9.78*x,1.72+10.71*y,154.48)]
        if not pinned or long:
            p.extend([(10.5*x+wave,3.22+9.77*y,149.4),(11.65*x+wave,8.45+6.41*y,(z+148)*.5),(11.09*x-wave,11.8+4*y,z+2.2),(10.15*x-wave,11.64+5*y,z)])
            rs=[.55,1.34,1.5,1.63,1.5,1.33,.68,.02]
        else:
            p.extend([(8.21*x,4.2+6.76*y,150.5+wave),(5.4*x,6.6+3.14*y,z-2.35)])
            rs=[.56,1.54,1.62,1.56,1.28,.03]
        lock(p,rs,.74,49,(x,y,0))
    if pinned:
        height=168.8 if i!=5 else 164.2
        # Overlapping twists around the hairpin, with no spherical bun primitive.
        for j in range(13):
            a=TAU*j/13
            p=[]
            for k in range(9):
                u=pi*(k/8-.5)
                t=a+.84*u
                p.append((6.68*cos(u)*sin(t),9.3+4.28*sin(u),height+5.45*cos(u)*cos(t)+.64*sin(2*u)))
            lock(p,[.41,1.02,1.42,1.98,2.05,1.94,1.52,1,.08],.91,59,(0,0,1))
        g.tube([(-10.4,9,height-2),(11.3,9,height+3.4)],[.13,.33],'cca461m',H)
        g.oval((11.2,9,height+3.4),(1,1,1),'579587g',H)
    if i==0:
        for j in range(13):
            a=j*TAU/13
            u,v=cos(a),sin(a);tail=rand(119,134)
            ps=[(u*2,12,168),(u*3.22,15+2*v,164),(u*4.64-1,16+3*v,154),(u*4.61-3.4,17.25+3*v,145),(u*3.79-5.2,16+2*v,138),(u*3.4-3.82,17+2*v,tail+2),(u*2.7-4.42,18+v,tail)]
            lock(ps,[1.42,1.67,1.96,1.82,1.42,.45,.011],.86,61,(u,v,0))
    if i==1:
        for j in range(11):
            x=(j-5)*1.07
            lock([(.55*x,-5,169.46),(.8*x,-8.2,167.79),(x,-11.31+x*x*.043,165.4),(x+1,-11.73+x*x*.046,rand(161.13,163.6))],[.49,1.06,.77,.015],.66,29,steps=3)
    if i==4:
        for j in range(21):
            x=rand(-7.9,7.9)
            lock([(x,-7.5+x*x*.04,150+abs(x)*.5),(x*.97,-9.6+x*x*.043,147.5+abs(x)*.31),(x*.82,-10+x*x*.041,143.8),(x*.66+rand(-1,1),-9.8,rand(138,142))],[.48,1.16,1.17,.01],.74,33)
    data=bpy.data.hair_curves.new(rig.name+'_Groom')
    data.add_curves(counts)
    data.attributes['position'].data.foreach_set('vector',points)
    radius=data.attributes.new('radius','FLOAT','POINT')
    radius.data.foreach_set('value',radii)
    data.materials.append(strand_material(hair))
    obj=bpy.data.objects.new(data.name,data)
    bpy.context.collection.objects.link(obj)
    obj.parent=rig;obj.parent_type='BONE';obj.parent_bone='Head'
    obj.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['Head'].length,0))@rig.data.bones['Head'].matrix_local.inverted()
    obj['strand_count']=len(counts)
    obj['usage']='Blender hair detail over the skinned game locks'
    return obj
