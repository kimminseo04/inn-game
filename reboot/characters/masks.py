"""Sculpted stage masks. Continuous shell split at the eye line, backed apertures and fitted inlays."""
from form import *
H='Head'
gold='e7b660m'
ink='110e17'
ivory='f6e7cc'
red='bc2925'
black='101925g'
pale='ffc46ce'
def mask(i,rig,scale,W):
    g=Mesh()
    shell=[ivory,'223e4dg','f9eacd','102632g','9d2d20','f8d8cd','38515ag','3f4651g','b16438','386484g','e5c193','902837','6d7954','251b2fg','1a4147g','3a254ag'][i]
    paint=[red,'f7dfae',red,gold,'32191c','a53a58',gold,ivory,ivory,ivory,red,gold,ivory,red,ivory,gold][i]
    width=[8.6,8.4,9.3,8.5,9.35,8.7][i] if i<6 else 8.85
    depth=11.9 if i!=4 else 12.2
    tip=11.8 if i in (2,3,13) else 10.7
    taper=.6 if i in (1,4,8) else .92
    def face(x,z,d=0):
        bridge=(1.1 if i!=2 else 2.05)*exp(-((z+2.9)/3.25)**2-(x/1.68)**2)
        return V((x*W,-depth+.064*x*x+.035*z*z-bridge-d,157.7+z))
    def width_at(z):
        v=z/(8.85 if z>0 else tip)
        return width*max(.00002,1-v*v)**(.42 if z>0 else .54)*(1+min(0,v)*.28*taper)
    def pos(u,z,d=0):return face(u*width_at(z),z,d)
    # The inner layer of the hood is visible through the two openings.
    slope=[.35,-.32,1.54,.86,1.38,-.45,.2,-.5,.34,.31,.4,-.25,.55,1.1,1,.25][i]
    height=[.8,.85,1.07,.84,1.12,.65,.8,.77,1,.78,.93,.79,.66,1.02,.73,.67][i]
    def slit(u,sign):
        t=min(1,max(0,(abs(u)-.165)/.574))
        return slope*(2*t-1)+.23*sin(pi*t)+sign*height*sin(t*pi)**.85
    us=[-1+k/56 for k in range(113)]
    for sign,stop in [(-1,-tip),(1,8.85)]:
        def edge(u):return slit(u,sign)
        rows=[[pos(u,edge(u)+(stop-edge(u))*sin(pi*k/60)) for u in us] for k in range(31)]
        g.grid(rows,shell,H,False,False)
        for side in [-1,1]:
            rim=[row[0 if side<0 else -1] for row in rows]
            g.tube(rim,.134,gold,H,7)
            g.grid([[p,p+V((0,1.12,0))] for p in rim],shell,H,False,False)
    def line(points,m=gold,r=.12,d=.14,smooth=3):
        # Interpolate the enamel on the curved shell.
        out=[]
        for (a,b),(c,e) in zip(points,points[1:]):
            for k in range(smooth):
                t=k/smooth
                out.append(face(a+(c-a)*t,b+(e-b)*t,d))
        out.append(face(*points[-1],d))
        radii=[r*(.06+.94*sin(pi*j/(len(out)-1))**.66) for j in range(len(out))]
        g.tube(out,radii,m,H,7)
    def dot(x,z,r,m,d=.15):
        g.oval(face(x,z,d),(r,.12+r*.38,r),m,H,12,7)
    def lozenge(x,z,r,m):
        g.grid([[face(x+u*r*(1-abs(v)),z+1.4*r*v,.18) for u in [-1,0,1]] for v in [-.995,-.6,0,.6,.995]],m,H,False,False)
    for s in [-1,1]:
        top=[];bottom=[]
        for sign,target in [(1,top),(-1,bottom)]:
            for k in range(43):
                u=s*(.165+.574*k/42)
                target.append(pos(u,slit(u,sign),.012))
            g.grid([[p,p+V((0,.62,0))] for p in target],ink,H,False,False)
            g.tube(target,[.035+.098*sin(pi*j/42) for j in range(43)],gold if sign<0 or i in (1,3,4,13) else paint,H,7)
        g.grid([[p.lerp(q,t/5)+V((0,.55,0)) for p,q in zip(top,bottom)] for t in range(6)],'08070c',H,False,False)
        if i in (2,3,4,7,9,13,15):
            # Narrow inlaid wick, behind the rim.
            pos0=pos(.437*s,slit(.437,0),-.28)
            g.oval(pos0,(.17,.14,.52),pale if i!=9 else '8cfffbe',H,10,7)
        if i==0:
            line([(s*1.2,1.45),(s*2.8,2.48),(s*4.7,2.85),(s*7.3,2.41)],'293842',.23)
            line([(s*2.1,-1.8),(s*4,-2.36),(s*5.4,-2.48),(s*7.5,-1.7)],red,.19)
            line([(s*5.4,-2.5),(s*5.2,-4.1),(s*3.7,-6.3)],gold,.13)
            dot(s*5.2,-3.67,.36,red)
            dot(s*4.83,-4.65,.15,red)
        elif i==1:
            for j in range(3):
                line([(s*1.5,-1.65-j*.73),(s*3.4,-2.62-j*.73),(s*5,-2.6-j*.73),(s*7.26,-1.22-j*.73)],gold if j==1 else '66bfb3g',.15)
            line([(s*1.8,2.65),(s*3.5,3.1),(s*5.35,2.8),(s*6.7,1.75)],gold,.22)
            dot(4.1*s,-5.3,.26,ivory)
        elif i==2:
            for j in range(3):
                line([(s*(1.53+j*.58),-3.05-j*1.39),(s*(4.3+j*.35),-2.52-j*1.05),(s*(6.7+j*.16),-.96-j*.92),(s*8,1.66-j*.72)],paint,.56-j*.1,.22)
            line([(s*.3,.92),(s*2,2.85),(s*4.3,3.7),(s*7.4,4.05)],paint,.48,.23)
            line([(s*.45,1.18),(s*2.1,3.44),(s*4.1,4.3)],gold,.12,.24)
            line([(0,-6.84),(s*1.16,-6.1),(s*2.05,-6.05)],red,.117)
        elif i in (3,13,15):
            line([(0,1.4),(s*2.7,3.16),(s*4.2,3.86),(s*4.9,6.35)],gold,.23)
            line([(s*2.6,3.05),(s*2.55,4.58),(s*1.9,5.8)],gold,.13)
            for j in range(3):
                x=2.8+j*1.38
                line([(s*x,-1.62+j*.43),(s*(x-.3),-4),(s*(x-1.8),-8.1+j*.99)],gold,.135)
                dot(s*(x-1.8),-8.1+j*.99,.22,pale)
        elif i==4:
            line([(s*.23,.14),(s*2.67,2.55),(s*5.3,3.22),(s*7.56,3.04)],ink,.66,.24)
            line([(s*.15,.99),(s*2.38,3.25),(s*4.8,3.94)],gold,.18,.21)
            line([(s*1.9,-2.71),(s*4.1,-2.9),(s*6.66,-1.7),(s*8,-.01)],ink,.38)
            line([(s*1,-4.3),(s*3.5,-4.27),(s*6.53,-3.68)],gold,.2)
            g.tube([face(s*4.22,-7.54,.4),face(s*5.4,-6.2,1.35),face(s*6.4,-3.02,1.66)],[1.05,.78,.018],ivory,H,14,6)
            line([(0,-6.53),(s*2,-6.03),(s*4.67,-6.77)],ink,.57,.32)
        elif i==5:
            line([(s*1.65,2.51),(s*3.2,3.13),(s*4.45,3.25),(s*6.8,2.19)],paint,.24)
            line([(s*1.66,-1),(s*3,-1.46),(s*5.4,-1.46),(s*7.36,-.68)],paint,.28)
            line([(s*6.8,-1.07),(s*5.35,-3.17),(s*4.92,-4.04),(s*3.41,-6.48)],gold,.14)
            for x,z,r in [(5.3,-3,.99),(3.36,-5.75,.6)]:
                for j in range(5):
                    a=j*2*pi/5
                    dot(s*(x+r*.71*sin(a)),z+r*.71*cos(a),r*.39,paint,.23)
                dot(s*x,z,r*.23,gold,.345)
        else:
            for j in range(1+i%3):
                line([(s*1.98,-2.23-j),(s*4.33,-3.31-j),(s*6.1,-2.59-j),(s*7.43,-1.08-j)],paint,.26)
            line([(s*1.5,2.1),(s*3.5,3.32),(s*6.86,2.28)],paint,.32)
            lozenge(s*4.1,-5.9,.45,gold)
    if i in (0,1):
        # Paired crescents face each other.
        s=1 if i==0 else -1
        p=[(s*1.16*cos(a),4.51+1.16*sin(a)) for a in [pi*(.29+1.42*k/28) for k in range(29)]]
        line(p,gold,.38,.22,1)
        dot(.5*s,4.51,.34,red if not i else pale)
        lozenge(0,-7.7,.48,gold)
    elif i in (2,8):
        g.oval(face(0,-4.6,.26),(1.01,.52,.59),ink,H,18,10)
        lozenge(0,4.5,1.02,paint)
        dot(0,4.5,.33,gold,.35)
    else:
        lozenge(0,3.95,1.16,gold)
        dot(0,3.95,.47,pale if i==3 else paint,.33)
        if i!=4:lozenge(0,-7.67,.64,paint)
    ob=g.finish(rig.name+'_Mask',scale,rig)
    ob['attachment']='Head'
