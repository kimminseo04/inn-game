from skeleton import *
from form import *
# ID, role, body scale, build, skin, coat, trim, trousers, hair
CAST=[
('Guest','주인공',.97,.96,'f2bd9a','26465a','b23a26','1e2333','20151a'),
('Sori','소리',.91,.90,'f8c6a3','dfaa4b','932e29','443042','39212a'),
('Yeon','접수원 연',1.02,.96,'f5e3ce','892633','203634','302032','18101b'),
('Yun','등지기 윤',1.12,1.04,'577481','163343','c17332','131c2b','d7dfcd'),
('Mu','주방장 무',1.05,1.45,'af4934','423433','d08539','21202a','211b20'),
('Dan','꽃비 손님 단',1.01,.94,'edd0d4','91607b','4d283f','532442','55263b'),
('Ferryman','뱃사공',1.04,1.08,'9e8873','354a4e','a78a52','232332','beb5a0'),
('Peddler','행상 영혼',.98,.95,'7ca499','475362','974738','282334','b2cac8'),
('Otter','수달 요괴',.83,1.14,'95664a','38655d','d19c4b','352628','493022'),
('Spring','물 정령',1,.92,'85c7c9','386f8f','97dedc','1e335b','1b4356'),
('Lodger','여관 투숙객',1.04,1.07,'ebba97','886a45','632d3b','393039','302a30'),
('Vendor','장터 상인',.96,1.13,'c58858','9c4936','db9948','302b30','3b2823'),
('Villager','요괴 마을 주민',1,.99,'b8b589','597052','bc6551','222f30','2a251e'),
('Watch','야간 순찰 요괴',1.12,1.19,'4c5773','252237','a34035','131722','1b1724'),
('Inspector','나루터 검문관',1.07,1.09,'d0ad86','274f56','912f31','17202b','261b1b'),
('Ringer','종지기',1.06,1.04,'837487','483556','bf9341','2d2133','ded4bf')]
gold='d8a858m'; bronze='925127m'; paper='f5dfb4c'; ink='130f18'; coral='b83931c'; ember='ff9d37e'; jade='59bdb4g'
H='Head'; P='Pelvis'; C='Chest'
def make(i):
    name,role,size,w,skin,coat,trim,dark,hair=CAST[i]
    skin+='s'; coat+='c';trim+='c';dark+='c';hair+='h'
    scale=size*.01
    spec=structure(w)
    rig=armature(name,spec,scale)
    rig['role']=role
    rig['roster']='principal' if i<6 else 'candidate'
    g=Mesh()
    loft=g.loft; oval=g.oval; tube=g.tube; box=g.box
    a=18*w
    big=(i==4)
    coatwidth=1.15 if big else 1
    def body(profiles,m,b=trunk,fold=.018):
        loft([(z,0,0,x*w,y*coatwidth) for z,x,y in profiles],m,b,48,fold)
    body([(83,16.9,11.6),(85,17.7,12.2),(89,17.6,12.7),(96,15,11.6),(103,12,10),(109,12.5,10.6),(119,15,11.3),(125,16,12.4),(131,17,11.6),(137,19,9.5),(140,16,8),(143,7,6)],coat)
    body([(137,5,5),(143,5,5),(147,4.7,5),(153,5.8,6)],skin,trunk,0)
    for s,L in SIDES:
        def leg(z):
            return mixbone([(43,'Shin'+L),(55,'Thigh'+L),(83,'Thigh'+L),(96,P)],z)
        def arm(z):
            return mixbone([(80,'Hand'+L),(86,'Forearm'+L),(104,'Forearm'+L),(114,'UpperArm'+L),(136,'UpperArm'+L),(145,'Clavicle'+L)],z)
        def limb(x,pr,m,b):
            loft([(z,s*x,0,r*w**.52,r*1.09) for z,r in pr],m,b,28,.046)
        limb(9,[(6,3.7),(12,4.6),(18,4.9),(30,6),(33,6.5),(35,8.1),(39,8.7),(45,7.7),(49,7.2),(55,8.2),(66,9.8),(79,10.2),(90,9.1),(94,7.9)],dark,leg)
        for z,r in [(14,4.91),(18,5.12),(28,6.14),(31,6.55),(33,6.82)]:
            limb(9,[(z-.55,r),(z+.55,r+.1)],trim if z==31 else coat,leg)
        foot='Foot'+L
        for z,d,m in [(2,2,'191720'),(4.9,3.7,'302229c')]:
            loft([(z+d*j,s*9,-5,5.6*r,12.6*r) for j,r in [(-.96,.89),(-.8,1),(.4,1),(.95,.85)]],m,foot,28)
        oval((s*9,0,8),(5,6.5,5),dark,foot)
        oval((s*9,-13,5.2),(4.95,5.4,2.55),coat,'Toe'+L)
        tube([(s*9-4,-9,6),(s*9,-11,8.4),(s*9+4,-9,6)],.57,trim,foot,8,4)
        # Long sleeve tapers and an articulated cuff
        def X(z):return a+max(0,138-z)*8/29 if z>=109 else a+8+(109-z)*5/26
        def sleeve(pr,m):
            loft([(z,s*X(z),0,r*w**.5,r*1.12*w**.5) for z,r in pr],m,arm,32,.043)
        sleeve([(86,4.4),(93,5.1),(99,6),(100,7.35),(103,8.3),(107,7.7),(111,7.4),(118,7.7),(129,8.2),(135,8.25),(139,6.8),(142,3.2)],coat)
        sleeve([(85,4.52),(87,4.82),(92,5.22),(96,5.9),(98,6.35)],dark)
        for z,r in [(86,4.83),(88,5.02),(96,6.2),(98,6.57),(102,8.44),(126,8.6)]:
            sleeve([(z-.42,r),(z+.42,r+.04)],gold if z in (88,96) else trim)
        loft([(z,s*(a+x),0,rx,ry) for z,x,rx,ry in [(73,14,1.05,3),(75,14,1.64,4.1),(79,13.6,1.95,4),(83,13,2.35,3),(89,12,2.8,3.2)]],skin,arm,20)
        for j,n in enumerate(DIGITS):
            bn=[n+str(k)+L for k in (1,2,3)]
            path=[spec[k][0] for k in bn]+[spec[bn[-1]][1]]
            base=.91 if j in [1,2] else 1.12 if not j else .82
            weights=[]
            for k in [2,1,0]:
                weights.extend([(path[k].z-.65,bn[k]),(path[k].z+.65,bn[k-1] if k else 'Hand'+L)])
            tube([path[0]+V((0,0,.8)),*path,path[-1]+V((0,0,-.48))],[base,base,base*.96,base*.8,base*.68,.17],skin,lambda z:mixbone(weights,z),9,3)
        # Layered crossed collar
        p=[(s*x*w,y*coatwidth,z) for x,y,z in [(5,-4,144),(7,-8.4,139),(5.4,-11.7,133),(2.3,-12.9,127),(-1,-12.7,123),(-7,-10.7,115),(-10,-7.9,109)][:5 if s<0 else 7]]
        for dx,m,width in [] if big else [(0,dark,2.8),(.32,paper if i!=3 else trim,1.65),(.64,trim,.83)]:
            g.ribbon([(x+s*dx,y-dx-(s==1)*.65,z) for x,y,z in p],width,m,trunk)
    body([(99,14.5,11.7),(100,14.6,11.9),(106,13.6,11.4),(110,13.7,11.35)],trim,trunk)
    for z,r in [(99,14.6),(102,14.55),(107,13.94),(109,13.9)]:
        body([(z,r,12.2),(z+.6,r,12.2)],gold if z in [99,109] else dark)
    # Split, pleated front panels follow their respective thighs
    hem=[69,65,52,56,61,44,61,68,70,49,58,65,64,60,55,52][i]
    for s,L in SIDES:
        def panelweight(z):
            return mixbone([(42,'Shin'+L),(56,'Thigh'+L),(78,'Thigh'+L),(97,P)],z)
        def panel(u,z):
            t=(99-z)/(99-hem)
            return (s*(.18+t*2+u*(15.75+4*t)*w),(-12.1-4.5*t+7*u*u+(.24+t*.5)*cos(19*u+t))*coatwidth,z+2*t*u)
        for lo,hi,m in [(hem,99, dark if i in (0,2,3) else paper if big else coat),(hem+.8,hem+2.3,trim),(hem+3,hem+3.45,gold)]:
            g.grid([[(x,y-(hi<99)*.38,z) for x,y,z in [panel(k/24,lo+(hi-lo)*j/16) for k in range(25)]] for j in range(17)],m,panelweight,False,False)
        for u in (.01,.93):
            tube([panel(u,hem+(99-hem)*k/12) for k in range(13)],.24,gold,panelweight,6)
    oval((0,-12.65*coatwidth,104),(3.1,1,3.1),gold,'Spine')
    oval((0,-13.5*coatwidth,104),(1.9,.58,1.9),jade if i!=3 else ember,'Spine')
    for j in range(3):
        tube([(1,-13,104),(4+j,-14,98),(5+j,-14,91),(4+j,-15,85-j)], [.28,.34,.51,.04],trim,P,7,3)
    # Costumes use the same skeletal anchors, with different garment cuts.
    if i in [1,7,11]:
        body([(129,20,14),(133,24,14),(137,23,13.8),(141,18,11),(145,8,9)],trim,trunk,.043)
        for j in range(3):
            body([(137+j*2,13-j,11),(139+j*2,14-j,12),(141+j*2,11-j,10)],trim,trunk,.046)
        for j in range(2):
            tube([(-8,-11,139),(-11,-12,132),(-9-j*3,-13,124),(-8-j*5,-12,118+j*4)],[2.9,3.2,2.6,2.34],trim,C,14,4,.32)
        oval((-9,-14,136),(2,1.25,2),gold,C)
    if i in [3,13,15]:
        body([(125,21,15),(130,25,15),(136,24,14),(141,18,12),(147,9,9)],dark,trunk,.02)
        for z,r in [(125,21),(128,24),(144,14)]:
            body([(z,r,15.4 if z<135 else 11),(z+.7,r+.5,15.6 if z<135 else 11.1)],gold)
        for j in range(17):
            x=(j-8)*1.85
            oval((x,-15.8*sqrt(1-(x/24)**2),125-3*cos(x*.15)),(.53,.53,1.35),gold if j%2 else jade,C,10,6)
        box((0,-16.48,126),(2.7,.61,2.7),bronze,C,.785)
        box((0,-17.1,126),(1.48,.42,1.48),ember,C,.785)
    if i in [5,9]:
        body([(132,24,13),(135,25,14),(138,22,14),(142,11,10)],'efc4b6c' if i==5 else trim)
        for j in range(25):
            x=(j-12)*1.73
            oval((x,-13.3*sqrt(1-(x/25)**2),132+abs(x)*.02),(1.65,1.6,2.82),'efc4b6c' if i==5 else trim,C,10,7,x*.032)
        for j in range(23):
            s=(-1)**j
            z=54+j*1.77
            u=.48+.26*sin(j*.65)
            x=abs(panel(u,z)[0])*s
            y=panel(u,z)[1]-.6
            oval((x,y,z),(.68,.29,1.26),gold if j%3==0 else 'ffcbc6c',lambda h:mixbone([(48,'Shin'+('.L' if s>0 else '.R')),(57,'Thigh'+('.L' if s>0 else '.R')),(78,'Thigh'+('.L' if s>0 else '.R')),(97,P)],h),9,6,s*.6)
    if i==2:
        body([(139,10,8.5),(142,9,7.2),(146,6,6)],dark)
        for j in range(4):
            z=113+j*4.55
            tube([(6,-11,z),(9,-10,z+.4),(12,-8,z+1)],.27,gold,trunk)
            oval((7,-11,z),(.63,.63,.63),gold,trunk,10,6)
    if i==0:
        g.ribbon([(-14,-5,140),(-11,-10,135),(-6,-13,129),(0,-14,123),(6,-11.8,116),(12,-8,110)],1.46,'553524c',trunk)
        for j in range(4):oval((-10+j*1.06,-11.71-j*.62,133-j*1.11),(.31,.49,.32),gold,trunk,8,6)
        box((6,-16,93),(2.2,.54,4.9),'b4703cm',P,.16)
        for z in (91,93,95):box((6+(z-93)*.16,-16.58,z),(1,.09,.16),ink,P,.16)
    if i==2:
        for z,m,d in [(94,dark,3.2),(94,paper,2.6)]:
            box((-13,-12,z),(5,d,8 if m==dark else 8.3),m,P,-.19)
        box((-13,-15.4,94),(.48,.4,8.25),gold,P,-.19)
    if big:
        g.grid([[(k*.1*width,-depth+2*(k/10)**2,z) for k in range(-10,11)] for z,width,depth in [(109,19,14.4),(115,17,14.63),(123,15,16.5),(132,13,15.66)]],paper,trunk,False,False)
        for s in (-1,1):
            tube([(s*11,-15,131),(s*12,-12,137),(s*13,-6,141),(s*14,2,142)],1.42,paper,trunk,9,4,.34)
        for j in range(3):
            tube([(-16+j*2,-13,97),(-18+j*2,-15,109),(-20+j*2,-16,116)],.75,'74402am',P)
            oval((-20+j*2,-16,116),(1,1,1.1),gold,P)
    g.finish(name+'_Wardrobe',scale,rig)
    portrait(i,rig,scale,skin,hair,coat,trim,dark)
    animate(rig,i,scale)
    return rig

def portrait(i,rig,scale,skin,hair,coat,trim,dark):
    g=Mesh()
    loft=g.loft; oval=g.oval; tube=g.tube; box=g.box
    big=i==4
    W=1.21 if big else 1.065 if i in [1,8] else 1
    # Jaw, cheek plane, brow ridge, nose bridge and tip share one surface.
    profile=[(146.9,1.4,-5.8,2.2),(147.6,3.6,-4.1,4.6),(149,5.3,-2,7.1),(151,6.85,-1,8.5),(153,7.62,-.1,9.45),(155,8.33,.1,9.55),(157,8.48,.4,9.62),(159,8.69,.41,9.96),(162,8.68,.61,10.3),(165,8.2,.8,9.6),(168,6.8,1.1,7.8),(170,4,1,5),(170.8,.5,1,.5)]
    def plane(v,a):
        x,y,z=v
        def gaussian(cx,cz,rx,rz):return exp(-((abs(x)-cx)/rx)**2-((z-cz)/rz)**2)
        if cos(a)>0:
            y+=.62*gaussian(3.3,157.6,2.25,1.35)-.65*gaussian(4.5,155.1,2.6,1.6)-.4*gaussian(3.3,159.8,2.55,.9)-1.45*gaussian(0,155.6,1.12,3.8)-1.08*gaussian(0,153.85,1.53,.95)-.94*gaussian(1,153.6,.69,.5)-.32*gaussian(0,151.1,2.2,1.1)
        return x*W,y,z
    rows=[]
    for p,q in zip(profile,profile[1:]):
        for k in range(5):
            z,x,y,d=[a+(b-a)*k/5 for a,b in zip(p,q)]
            rows.append((z,0,y,x,d))
    loft(rows,skin,lambda z:{'Jaw':f,'Head':1-f} if (f:=min(.72,max(0,(151-z)*.21))) else H,88,fn=plane)
    lips='963c39' if i not in [3,4,13] else '3a1824'
    for s,L in SIDES:
        oval((s*8.28*W,.1,155),(1.52,1.45,2.74),skin,H,16,12,s*.23)
        oval((s*8.77*W,-1,155),(.76,.41,1.72),lips,H,12,9,s*.23)
        oval((s*.85,-11.17,153.42),(.32,.16,.145),'763f38',H)
        for path,m,b in [([(0,-10.04,151.12),(.72,-10,151.24),(1.4,-9.75,151.2),(2.17,-9.29,151.1)],lips,H), ([(0,-9.9,150.81),(.85,-9.84,150.78),(1.7,-9.54,151),(2.18,-9.18,151.1)],'bc645c' if not big else lips,'Jaw')]:
            tube([(s*x,y,z) for x,y,z in path],[.23,.23,.14,.018],m,b,9,4)
        X=s*3.48*W
        lit=i in [2,3,7,9,13,15]
        # almond-shaped sclera, shaped lids and glint
        for upper in (1,-1):
            arcs=[]
            for j in range(17):
                t=j/16; u=2*t-1
                arcs.append((s*(3.55+2.22*u)*W,-9.02+u*.95-.19*sin(t*pi)-.15+.34*u*u,157.48+.31*u+upper*(1 if upper==1 else .65)*sin(t*pi)))
            tube(arcs,[.025+(.23 if upper==1 else .083)*sin(pi*k/16) for k in range(17)],ink if upper==1 else lips,H,7)
            if upper==1:top=arcs
            else:
                g.grid([[V(a).lerp(V(b),k/6)+V((0,-.18*sin(pi*k/6),0)) for a,b in zip(top,arcs)] for k in range(7)],'211723' if lit else 'f6e7d7',H,False,False)
        eye='Eye'+L
        oval((X,-9.49,157.58),(.84,.27,.82),ember if lit else '643a24g',eye,20,12)
        oval((X,-9.74,157.6),(.21 if lit else .52,.16,.71),ink,eye)
        oval((X-.23,-9.92,157.99),(.16,.08,.16),'ffe8c5e',eye,8,5)
        tube([(s*x*W,y,z) for x,y,z in [(1.3,-9.99,159.9),(3.3,-9.74,160.5),(5.1,-8.68,160.55),(6.72,-7.22,159.94)]],[.18,.39,.28,.025],hair if i!=3 else ink,H,9,5)
        if i in [2,5,9,13]:
            tube([(s*5.1,-8.56,157.6),(s*6.6,-6.6,158.1),(s*7.53,-4.44,159.7)],[.25,.38,.018],coral,H,8,4)
            for j in range(3):oval((s*(5.7-j*.53),-7.52-j*.41,155.6-j*.39),(.17,.13,.16),gold,H,9,6)
        if i in [2,3,5,7,9,15]:
            tube([(s*9,-1,153.6),(s*9.62,-1.7,148),(s*9.5,-2,144)],.105,gold,H,6)
            oval((s*9.5,-2,146),(.62,.65,1.77),jade if i!=5 else 'ed8986g',H)
    # sculpted hair cap with rising frontal hairline
    def hairline(v,a):
        x,y,z=v
        h=142+21*max(0,cos(a))**.68
        return x,y,h+(z-142)*(172-h)/30
    loft([(142+t*30,0,1,9.34*W*sqrt(1-max(0,(t-.63)/.37)**2),11.4*sqrt(1-max(0,(t-.63)/.37)**2)) for t in [0,.12,.25,.4,.52,.61,.72,.82,.89,.94,.975,.998]],hair,H,56,.02,hairline)
    for s,L in SIDES:
        for j in range(6):
            length=(14 if i in [0,5,9,3] else 3) if j<3 else 0
            x=s*W
            pts=[(x*(j*.9),-1,171.3-j*.37),(x*(3.35+j*.72),-7.86+j*.27,167.5),(x*(6.32+j*.51),-7.91+j*.88,161.54),(x*(8.6+j*.31),-5+j*1.55,154-j*.72),(x*(8.2+j*.45),-5+j*1.86,149-length-j*.57)]
            tube(pts,[1,1.41,1.21,.98,.03],hair,H,10,4,.72)
        if i in (0,1,5,9,10,11):
            for j in range(4):
                tube([(s*2+j*.24,-5,170.4),(s*(2+j),-10,165.7),(s*(4+j),-10.4+j*.54,162.6),(s*(5.6+j),-8.7+j*.81,159.6-j*.55)],[1.5,1.32,.85,.03],hair,H,9,4,.58)
    if i==1:
        for j in range(9):
            x=-6.65+1.63*j
            tube([(x*.7,-6,169),(x,-10.6+.066*x*x,165),(x+.4,-10.5+.058*x*x,161.52+.44*cos(j))],[1.81,1.43,.17],hair,H,10,4,.48)
    if i in (0,2,5,10,14):
        oval((0,8,169),(7.45,6.89,6.8),hair,H,24,16)
        tube([(-11,6,167),(11,6,172)],.38,gold,H)
        oval((11,6,172),(1.27,1.3,1.27),jade,H)
        if i==0:
            tube([(0,10,169),(-2,14,162),(-4,15,151),(-6,14,140),(-4,17,133)],[3.8,5.5,4.7,3.3,.18],hair,H,18,4)
    if i in [0,1]:
        for s in (-1,1):
            tube([(8,-6,162),(8+s*2,-7,164),(8+s*2.6,-6,162.5),(8,-5,162)],.34,coral,H,8,4)
        oval((8,-6.3,162.1),(.91,.72,.91),jade,H)
    def flower(x,y,z,r):
        for j in range(7):
            a=TAU*j/7
            oval((x+r*.57*sin(a),y,z+r*.57*cos(a)),(.31*r,.24*r,.64*r),'ed9a9fc' if j%2 else 'ffc6adc',H,10,7,a)
        oval((x,y-.74,z),(.28*r,.25*r,.28*r),gold,H)
    if i in [2,3,4,12,13]:
        for s in [-1,1]:
            if i==3:
                p=[(s*6,0,166),(s*11,1,172),(s*15,2,181),(s*14,3,191)]
                tube(p,[2.3,1.8,1.24,.06],bronze,H,13,4)
                for x,z in [(11,172),(14,179)]:tube([(s*x,1,z),(s*(x+5),1,z+3),(s*(x+7),1,z+9)],[1.5,.93,.035],gold,H,10,4)
            elif i==2:
                for y,r,m in [(1,4.8,'fcdfb9c'),(-1.7,3.2,coral),(-3.8,1.24,gold)]:
                    tube([(s*7,y,165),(s*9.2,y,171),(s*12.2,y+1,181-(y<0)*2)],[r,r*.68,.05],m,H,16,3,.63)
            else:
                tube([(s*7,0,166),(s*12,0,171),(s*13,0,178 if not big else 175)],[3.5,2.16,.05],paper,H,14,4)
        if i==2:
            box((0,-10.95,163.6),(1.56,.21,1.56),coral,H,.785)
            box((0,-11.26,163.6),(.75,.2,.75),gold,H,.785)
    if big:
        loft([(161,0,1,11.8,11.9),(163,0,1,12,12.34),(166,1,1,11.65,12)],paper,H,44,.032)
        for s in (-1,1):
            tube([(s*3,-9,150),(s*4,-10.6,151.4),(s*4.5,-10.8,154)],[1.08,.9,.04],paper,'Jaw',12,4)
            for j in range(6):tube([(s*(4+j),-7+j*.3,150+j*.72),(s*(4+j*.64),-8,146),(s*(2+j),-7,141+j*.61)],[1.4,1.9,.06],hair,'Jaw',10,3)
    if i in (5,11):
        for x,y,z,r in [(8,-5,167,4.6),(4,-7,171,3.5),(10,-5,161,2.6),(-8,-4,165,2.9)]:flower(x,y,z,r)
        if i==5:
            for j in range(9):
                a=(j-4)*.38
                tube([(0,6,166),(16*sin(a),5,166+15*cos(a))],[.29,.12],gold,H)
                flower(16*sin(a),4,166+15*cos(a),2.35)
    if i in (3,7,9,15):
        for r in [15.5,16.4]:
            tube([(r*sin(a*.06283),6,159+r*cos(a*.06283)) for a in range(101)],.22,gold if i!=9 else jade,H,6)
        for s in [-1,1]:
            x=16*s
            tube([(x,6,160),(x,5,150)],.14,gold,H)
            loft([(z,x,5,r,r) for z,r in [(142,1.1),(144,2.7),(148,2.7),(150,1.1)]],ember if i!=9 else '72f2efe',H,12)
            for z in [142,149.7]:box((x,5,z),(1.85,1.82,.39),bronze,H)
    if i in (6,13,14):
        loft([(163,0,0,20,19),(164,0,0,20.8,19.8),(169,0,0,11.6,11.5),(175,0,0,3,3)],dark if i!=6 else 'b28c55c',H,48,.023)
        loft([(163,0,0,20.4,19.5),(163.6,0,0,21,20)],gold,H,48)
    if i==8:
        for s in (-1,1):
            oval((s*8,0,166),(3,2,3.4),hair,H)
            oval((s*4,-9,152),(4.4,2,3.3),'e1bc8bc',H)
            for j in range(3):tube([(s*5,-11,152+j*.6),(s*14,-12,150+j*2)],.09,paper,H)
        oval((0,-12,154),(1.83,1,1.12),ink,H)
    g.finish(CAST[i][0]+'_Portrait',scale,rig)
