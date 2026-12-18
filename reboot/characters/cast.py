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
    w*=.948 if i!=4 else .917
    spec=structure(w)
    rig=armature(name,spec,scale)
    rig['role']=role
    rig['roster']='principal' if i<6 else 'candidate'
    g=Mesh()
    loft=g.loft; oval=g.oval; tube=g.tube; box=g.box
    a=18*w
    big=(i==4)
    from tailor import tailor
    tailor(g,i,w,coat,dark,trim,skin)
    for s,L in SIDES:
        def arm(z):
            return mixbone([(80,'Hand'+L),(86,'Forearm'+L),(104,'Forearm'+L),(114,'UpperArm'+L)],z)
        loft([(z,s*(a+x),0,rx,ry) for z,x,rx,ry in [(73,14,1.05,3),(75,14,1.64,4.1),(79,13.6,1.95,4),(83,13,2.35,3),(89,12,2.8,3.2)]],skin,arm,20)
        for j,n in enumerate(DIGITS):
            bn=[n+str(k)+L for k in (1,2,3)]
            path=[spec[k][0] for k in bn]+[spec[bn[-1]][1]]
            base=.91 if j in [1,2] else 1.12 if not j else .82
            weights=[]
            for k in [2,1,0]:
                weights.extend([(path[k].z-.65,bn[k]),(path[k].z+.65,bn[k-1] if k else 'Hand'+L)])
            tube([path[0]+V((0,0,.8)),*path,path[-1]+V((0,0,-.48))],[base,base,base*.96,base*.8,base*.68,.17],skin,lambda z:mixbone(weights,z),9,3)
        for j,n in enumerate(DIGITS[1:]):
            start=spec[n+'1'+L][0]
            p=spec[n+'3'+L][1]
            oval(p+V((s*.63,0,.67)),(.14,.51,.64),'deb199s',n+'3'+L,9,6)
            tube([start+V((s*1.22,0,1.1)),start+V((s*1.48,0,2.17)),V((s*(a+15.08),start.y*.5,81))],[.15,.225,.025],skin,'Hand'+L,5,3)
    if i==0:
        tube([(0,-14.2,104),(3,-14.75,101),(5,-16.55,99),(5.35,-17.5,97)],[.29,.23,.2,.19],bronze,P,7,3)
        oval((5.35,-18.1,97),(.38,.19,.38),gold,P,10,6)
        box((6,-17.5,93),(2.2,.54,4.9),'b4703cm',P,.16)
        for z in (91,93,95):box((6+(z-93)*.16,-18.08,z),(1,.09,.16),ink,P,.16)
    if i==2:
        for z,m,d in [(94,dark,3.2),(94,paper,2.6)]:
            box((-13,-14,z),(5,d,8 if m==dark else 8.3),m,P,-.19)
        box((-13,-17.4,94),(.48,.4,8.25),gold,P,-.19)
    if big:
        for j in range(3):
            tube([(-16+j*2,-13,97),(-18+j*2,-15,109),(-20+j*2,-19,116)],.75,'74402am',P)
            oval((-20+j*2,-19,116),(1,1,1.1),gold,P)
    g.finish(name+'_Wardrobe',scale,rig)
    portrait(i,rig,scale,skin,hair,coat,trim,dark)
    animate(rig,i,scale)
    return rig

def portrait(i,rig,scale,skin,hair,coat,trim,dark):
    g=Mesh()
    loft=g.loft; oval=g.oval; tube=g.tube; box=g.box
    big=i==4
    W=1.21 if big else 1.065 if i in [1,8] else 1
    from masks import mask
    mask(i,rig,scale,W)
    oval((0,0,158.2),(8.32*W,9.15,11.16),'17141ac',H,36,24)
    for s,L in SIDES:
        if i in [2,3,5,7,9,15]:
            tube([(s*9,-1,153.6),(s*9.62,-1.7,148),(s*9.5,-2,144)],.105,gold,H,6)
            oval((s*9.5,-2,146),(.62,.65,1.77),jade if i!=5 else 'ed8986g',H)
    from groom import groom
    groom(g,rig,i,W,hair,scale)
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
    if big:
        loft([(161,0,1,11.8,11.9),(163,0,1,12,12.34),(166,1,1,11.65,12)],paper,H,44,.032)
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
            for j in range(3):tube([(s*5,-10,152+j*.6),(s*14,-12,150+j*2)],.09,paper,H)
    g.finish(CAST[i][0]+'_Portrait',scale,rig)
