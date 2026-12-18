"""Sewn robe, sleeves, wrapped shoes and lower drape. Dimensions in rig centimetres."""
from form import *
from skeleton import SIDES
import random
P='Pelvis'; C='Chest'
gold='ba8e50m';lining='dbc7a2c'; ink='181619c'
def gauss(t):return exp(-t*t)
def interp(profile,z):
    for j,p in enumerate(profile[1:]):
        if z<=p[0]:
            q=profile[j]
            t=max(0,(z-q[0])/(p[0]-q[0]))
            return tuple((1-t)*x+t*y for x,y in zip(q[1:],p[1:]))
    return profile[-1][1:]

def tailor(g,i,w,coat,dark,trim,skin):
    rng=random.Random(i+38)
    big=i==4
    short=i in (0,1,8)
    broad=i in (3,4,6,11,13,14,15)
    a=18*w
    depth=1.26 if big else 1.03 if broad else .94
    hem=[66,59,42,39,57,29,53,64,61,36,55,61,58,50,51,46][i]
    profile=[(84,18.5,12.5,1.3),(90,18.3,12.53,1.0),(95,17.55,11.86,.61),(100,15.75,10.41,.32),(106,14.88,10.14,0),(111,15.46,10.86,-.05),(117,16.73,11.47,-.47),(122,17.51,12.42,-.96),(126,17.62,12.68,-1.02),(130,17.66,11.77,-.32),(134,18.54,10.43,0),(137,19.47,9,.16),(139,17.91,8.38,.4),(141,13.1,7.46,.53),(143,8.48,6.28,.13),(144,5.76,5.8,0)]
    def radius(z):
        x,y,cy=interp(profile,z)
        tuck=min(1,max(0,(102-z)*.28))
        return ((x-2.8*tuck)*w,(y-2.15*tuck)*depth,cy*(1-tuck) if not broad else cy*.24)
    def crease(z,q):
        tension=gauss((z-113)/8)+.58*gauss((z-98)/6)
        return (.37*sin(7*q+.07*z)+.21*cos(12*q-.16*z)+.12*cos(18*q+z*.13))*(.57+tension)+tension*(.42*sin(1.26*z+4*sin(q)+sin(4*q))+.21*cos(2.1*z-5*sin(q)))+.56*gauss((z-132)/6)*cos(11*q+z*.35)
    def shape(q,z,d=0):
        x,y,cy=radius(z);dr=crease(z,q)+d
        return V(((x+dr)*sin(q),cy-(y+dr)*cos(q),z))
    def front(x,z,off=0):
        q=asin(max(-.996,min(.996,x/radius(z)[0])))
        p=shape(q,z)
        return V((x,p.y-off,z))
    # Slightly asymmetrical folds pulling into the sash and underarms.
    g.grid([[shape(j*TAU/56,84+k*60/49) for j in range(56)] for k in range(50)],coat,trunk)
    g.loft([(z,0,y,rx*(1.14 if broad else 1),ry) for z,y,rx,ry in [(136,0,8.6,6.8),(141,.12,6.5,5.6),(144,.3,5.02,5.1),(148,.24,4.85,5.18),(150,.1,5,5.3),(154,.1,6,6)]],skin,trunk,32)
    def cloth_strip(centres,half,m,d,b=trunk):
        rows=[]
        for j,(x,z) in enumerate(centres):
            before=centres[max(0,j-1)];after=centres[min(len(centres)-1,j+1)]
            dx,dz=after[0]-before[0],after[1]-before[1]
            ll=hypot(dx,dz)
            row=[]
            for k in [-1,-.86,-.42,0,.42,.86,1]:
                X=x+half*k*dz/ll;Z=z-half*k*dx/ll
                p=front(X,Z,(d+.26*(1-k*k))*min(1,max(0,(Z-108)/3.4)))
                row.append(p)
            rows.append(row)
        g.grid(rows,m,b,False,False)
        return rows
    # Inset v-neck and contour-following lapels
    for s in [-1,1]:
        count=33 if s==1 else 19
        p=[]
        for j in range(count):
            t=j/32
            z=144.1-35.9*t
            x=s*(5.1+1.19*sin(t*pi*2)-15.86*t**1.67)*w
            p.append((x,z))
        if not big:
            d=.77 if s==-1 else 1.51
            laps=cloth_strip(p,2.65,dark,d)
            mid=cloth_strip(p,2.16,lining if not broad else trim,d+.22)
            inner=cloth_strip(p,1.48,coat,d+.35)
            for k in (0,-1):
                g.tube([v[k] for v in inner],.09,gold,trunk,5)
            for j in range(2,count-1,2):
                g.tube([mid[j][0],mid[j][0].lerp(mid[j+1][0],.38)],.059,trim,trunk,4)
    # Soft fabric outside the nape with a rolled upper edge.
    g.loft([(z,0,0,x,y) for z,x,y in [(139,10,8),(142,8.6,7.25),(145.1,6.6,6.52),(145.6,6.38,6.33)]],dark,trunk,36,.026,lambda v,q:(v[0],v[1],v[2]-2.4*max(0,cos(q))))
    if i==0:
        centres=[((-13+26*t)*w,140-34*t) for t in [j/37 for j in range(38)]]
        leather=cloth_strip(centres,1.36,'56362bc',2.63)
        for k in [0,-1]:g.tube([p[k] for p in leather],.11,'93694bc',trunk,5)
        back=[leather[0]]+[[V((x*w+1.39*u,y,z)) for u in [-1,-.86,-.42,0,.42,.86,1]] for x,y,z in [(-13,-4,141.5),(-13,0,142),(-13,5,141),(-11,8.1,138),(-8,9.8,134),(-4,11.15,128),(1,11.37,122),(6,11.19,116),(9,10.05,111),(11,7.3,108)]]
        for row in back[5:]:
            for v in row:
                q=pi-asin(max(-.997,min(.997,v.x/radius(v.z)[0])))
                v.y=shape(q,v.z).y+.5
        back[0]=list(reversed(back[0]))
        g.grid(back,'56362bc',trunk,False,False)
        for k in [0,-1]:g.tube([p[k] for p in back],.11,'93694bc',trunk,5)
        g.oval(leather[0][3],(1.68,.6,1.6),gold,trunk,16,8)
        for k in [8,10,12]:g.oval(leather[k][3]+V((0,-.1,0)),(.25,.16,.25),gold,trunk,9,6)
    if i in (1,7,11,3,5,9,13,15):
        scarf=i in (1,7,11)
        m=trim if scarf else dark if broad else 'c98985c' if i==5 else trim
        for j in range(3 if scarf else 2):
            rows=[]
            for k in range(9):
                t=k/8
                row=[]
                for l in range(50):
                    q=l*TAU/50
                    r=1.3*sin(pi*t)+.42*cos(8*q+3*t)+.25*sin(15*q-4*t)
                    x=(18.55 if scarf else 21.75)*w*(1-.26*j)-6*t
                    y=14.6*depth-j*2.16-t*2
                    z=136+9.15*t+j*2.27+1.22*sin(2*q+t)+.65*sin(5*q+t*3)-(5.63 if scarf else 8.1)*max(0,cos(q-.22*j))**3
                    row.append(((x+r)*sin(q),-(y+r)*cos(q),z))
                rows.append(row)
            g.grid(rows,m,trunk,False)
            g.tube(rows[0]+[rows[0][0]],.13 if scarf else .23,gold if not scarf else dark,trunk,5)
        if scarf:
            for j in range(2):
                pts=[(-7-j*3+1.1*sin(k*.46),-16.75+j*.4+.51*cos(k*.36),137-k*(1.26-.32*j)) for k in range(17)]
                g.ribbon(pts,2.3,m,trunk)
                for l in range(7):
                    x,y,z=pts[-1]
                    g.tube([(x+l*.67-2,y,z),(x+l*.67-2.2,y-.22,z-rng.uniform(1,3))],[.12,.02],m,trunk,4)
        if i in (3,13,15):
            for j in range(15):
                q=(j-7)*.104
                x,y,z=rows[0][0]
                p=V((21.6*w*sin(q),-15.84*depth*cos(q),136.13+1.2*sin(2*q)+.65*sin(5*q)-8.1*cos(q)**3))
                g.tube([p+V((0,.6,.6)),p+V((0,0,-1.3))],.077,gold,C,5)
                g.oval(p+V((0,0,-1.6)),(.45,.47,1.08),gold if j%2 else '478e8dg',C,9,6)
    # Sleeves and trousers, with local compression wrinkles at elbows, knees and gathers.
    for s,L in SIDES:
        def leg(z):return mixbone([(43,'Shin'+L),(55,'Thigh'+L),(84,'Thigh'+L),(97,P)],z)
        def arm(z):return mixbone([(81,'Hand'+L),(85,'Forearm'+L),(104,'Forearm'+L),(114,'UpperArm'+L),(133,'UpperArm'+L),(142,'Clavicle'+L)],z)
        def axis(z):
            return a+(8+(109-z)*5/26 if z<109 else 8*(138-z)/29)
        def sleeve(q,z,extra=0):
            r,off=interp([(83,3.35,0),(87,3.71,0),(94,4.32,.15),(99,4.62,.23),(100,5.79,.4),(101,6.72,.38),(104,6.32,.41),(108,5.93,.37),(112,5.64,.25),(117,5.96,.12),(123,6.14,0),(129,6.31,-.27),(133,6.7,-.58),(135.5,6.82,-1.3),(137.4,6.54,-2.14),(139.4,4.82,-3.24),(140.66,2.7,-5.34),(141.32,.71,-6.26)],z)
            crease=.31*cos(7*q+.078*z)+.23*sin(12*q-.094*z)+.11*sin(17*q+.071*z)
            pinch=.64*gauss((z-106+s)/6.3)+.27*gauss((z-130)/4)
            dr=(crease+pinch*(.74*sin(1.57*z+3*sin(q)+s)+.41*sin(2.64*z-1.43*cos(3*q))))*min(1,max(.12,(z-96)/6))*min(1,(142-z)/5)
            r=r*w**.54+dr+extra
            return V((s*(axis(z)+off+r*sin(q)),-r*1.13*cos(q),z-.6*sin(q)*gauss((z-137)/5)))
        def sleeve_part(lo,hi,steps,m,d=0):
            g.grid([[sleeve(j*TAU/36,lo+(hi-lo)*k/steps,d) for j in range(36)] for k in range(steps+1)],m,arm)
        sleeve_part(83.7,141.32,72,coat)
        sleeve_part(83.4,97.7,14,dark,.15)
        for z in (85,89.2,93.4,96.6):
            row=[sleeve(q,z+.48*sin(q+.6*s),.28) for q in [j*TAU/32 for j in range(33)]]
            g.tube(row,.23,trim if z!=89.2 else gold,arm,6)
        for q in (.86,2.36):
            g.tube([sleeve(q,101+j*1.1,.015) for j in range(32)],.065,coat,arm,5)
        # Shape the leg in profile, leaving room for the kneecap and calf.
        rows=[]
        pr=[(6,3.72,4,0),(13,3.55,4.3,.46),(26,4.71,5.52,1.32),(31,5.24,5.96,1.45),(33,5.2,5.62,1),(35,7.49,7.62,.92),(38,7.23,7.33,.45),(45,6.54,6.85,.31),(49,6.18,7.12,-.16),(54,6.6,7.18,.12),(62,7.77,8.63,.41),(73,8.9,9.91,.81),(81,9.2,10.13,.71),(87,9.14,10.18,.4),(94,7.41,9.54,.7)]
        for k in range(49):
            z=6+k*88/48
            rx,ry,dy=interp(pr,z)
            row=[]
            for l in range(32):
                q=l*TAU/32
                pinch=gauss((z-38)/4)+.76*gauss((z-49)/4.65)
                dr=.27*sin(9*q+.06*z)+.21*sin(6*q-.09*z)+pinch*(.48*sin(z*1.5+sin(q)*2.5)+.36*cos(2*z+3*q+s))
                row.append((s*(9+(.12*w+.26)*sin((z-49)/12)+(rx*w**.45+dr)*sin(q)),dy-(ry+dr)*cos(q),z))
            rows.append(row)
        g.grid(rows,dark,leg)
        # Tapered ankle wraps and shoes with continuous instep.
        for j in range(6):
            z=11+j*3.72
            r=4.28+j*.305
            g.loft([(z+k,9*s,.4+j*.17,r*w**.35+k*.083,(r+k*.074)*1.13) for k in [-1.5,-1,.5,2.25,2.52]],coat if j!=5 else trim,leg,22,.018,lambda v,q:(v[0],v[1],v[2]+.68*sin(q+.55*j)))
        foot='Foot'+L
        def shoe(z):return foot
        g.loft([(z,9*s,y,rx,ry) for z,y,rx,ry in [(.07,-5.6,4.52,11.23),(.48,-5.7,4.99,11.74),(1.47,-5.74,5.22,11.93),(2.1,-5.74,5.12,11.9)]],'1c1716',foot,28)
        g.loft([(z,s*9,y,rx,ry) for z,y,rx,ry in [(1.7,-5.7,5.12,11.75),(2.6,-5.64,5.21,11.76),(4,-5.58,5.09,11.58),(5.16,-4.8,4.83,10.62),(6.38,-2.3,4.65,8.11),(8.41,-.5,4.44,6.14),(11,.35,4.25,5),(14,.33,4.35,4.8)]],'332326c',foot,32,.009)
        for k in range(3):
            y=-7.5+k*1.5
            g.tube([(s*9+x,y+.06*x*x,7.84+.65*k-.15*x*x) for x in [-4,-3,-1,1,3,4]],.21,trim,foot,6,2)
        # Outer robe wraps to centre back. Side splits let the legs separate.
        def panelweight(z):return mixbone([(42,'Shin'+L),(56,'Thigh'+L),(78,'Thigh'+L),(98,P)],z)
        def panel(q,t,offset=0):
            z=102-(102-hem)*t
            f=min(1,max(0,(t*(102-hem)-4)/12))
            dr=(.71*sin(12*q+.85*t+s*.33)+.36*cos(20*q-1.46*t)+.21*sin(27*q+t)+.16*cos(7*t+q*5))*(.52+.79*t)
            z+=t**3*(1.17*sin(q*4+.5*s)+.83*cos(7*q)-2.6*sin(q)**2)
            rx=w*(16.08+4.96*f+3.2*t)+dr+offset
            ry=depth*(11.64+4.17*f+1.72*t)+dr+offset
            return V((s*(.14+t*.63+rx*sin(q)),.08-ry*cos(q),z))
        for lo,hi in [(.004,1.525),(1.531,pi-.007)]:
            base=dark if i in (0,2,3,13) else lining if big and lo<1 else coat
            for b,e,d,m,n in [(0,1,0,base,23),(.912,.986,.17,trim,4),(.88,.889,.19,gold,1),(.983,.995,.19,gold,1)]:
                g.grid([[panel(lo+(hi-lo)*k/28,b+(e-b)*j/n,d) for k in range(29)] for j in range(n+1)],m,panelweight,False,False)
            for q in (lo,hi):g.tube([panel(q,k/24,.1) for k in range(25)],.137,gold,panelweight,6)
            for j in range(9):
                q=lo+.11+.159*j
                pts=[panel(q+.056*sin(t),.831+.043*cos(t),.16) for t in [k*pi/4 for k in range(9)]]
                g.tube(pts,.081,gold,panelweight,4)
        if i in (5,9):
            for j in range(15):
                q=.13+.71*rng.random();t=.23+.53*rng.random()
                g.oval(panel(q,t,.15),(.56,.28,1.2),gold if j%3==0 else 'edbfb5c',panelweight,9,5,s*.64)
    if big:
        g.grid([[(k*.1*width,-d+2*(k/10)**2,z) for k in range(-10,11)] for z,width,d in [(108,19,16),(115,17,17),(123,15,18),(132,13,16.1)]],lining,trunk,False,False)
        for s in (-1,1):
            g.tube([(s*11,-15,131),(s*12,-12,137),(s*13,-6,141),(s*14,2,142)],1.42,lining,trunk,9,4,.34)
    # Layers of tied fabric at the natural waist.
    for layer in range(3):
        rows=[]
        for k in range(6):
            t=k/5
            row=[]
            for j in range(44):
                q=j*TAU/44
                z=98.85+layer*3.21+t*4.71+.81*sin(q+layer*.71)+.31*sin(q*4+layer)
                r=.26*sin(t*pi)+.2*cos(6*q+t*2)
                row.append(((17.67-layer*.47+r)*w*sin(q),-(13.68-.29*layer+r)*depth*cos(q),z))
            rows.append(row)
        g.grid(rows,trim if layer!=1 else dark,trunk,False)
        g.tube(rows[0]+[rows[0][0]],.131,gold,trunk,6)
    for j in range(3):
        g.tube([(1,-14*depth,104),(3+j,-15*depth,98),(5+j,-16.8*depth,91),(4+j,-17.5*depth,85-j)],[.31,.34,.44,.025],trim,P,7,4)
    x=0
    for r,y,m in [(3.02,13.9,gold),(2.61,14.53,dark),(2.19,14.76,gold),(1.58,15.01,'569b8cg' if i!=3 else 'ffa23be')]:
        g.oval((x,-y*depth,104),(r,.74,r),m,'Spine',20,9)
