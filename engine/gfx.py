"""Rozana Ek Kahani reel engine — graphics library (backgrounds, characters, props, fx)."""
import numpy as np, cv2, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
FB='/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
W,H=1080,1920; M=1.10; BW,BH=int(W*M)//2*2,int(H*M)//2*2; OX,OY=(BW-W)/2,(BH-H)/2; K=2
def P(x,y): return ((x+OX)*K,(y+OY)*K)
def Ls(pts): return [P(x,y) for x,y in pts]
def A4(c,a=255): return tuple(int(v) for v in c[:3])+(a,)
def grad(stops):
    ys=np.arange(BH)-OY; cols=np.zeros((BH,3)); yk=[s[0] for s in stops]
    for c in range(3): cols[:,c]=np.interp(ys,yk,[s[1][c] for s in stops])
    return Image.fromarray(np.repeat(cols[:,None,:],BW,1).astype(np.uint8)).resize((BW*K,BH*K),Image.BILINEAR)
def newfg():
    im=Image.new('RGBA',(BW*K,BH*K),(0,0,0,0)); return im,ImageDraw.Draw(im)
def bgr(img): return np.ascontiguousarray(np.array(img.convert('RGB').resize((BW,BH),Image.LANCZOS))[:,:,::-1])
def pack(fg):
    a=np.array(fg.resize((BW,BH),Image.LANCZOS)); al=a[:,:,3:4].astype(np.uint16)
    pm=(a[:,:,2::-1].astype(np.uint16)*al//255).astype(np.uint8); inv=np.repeat(255-a[:,:,3:4],3,2)
    return np.ascontiguousarray(pm),np.ascontiguousarray(inv)
def glow(spots,blur=60):
    q=np.zeros((BH//4,BW//4,3),np.uint8)
    for (x,y,r,col,i) in spots: cv2.circle(q,(int((x+OX)/4),int((y+OY)/4)),max(1,int(r/4)),tuple(int(v*i) for v in col[::-1]),-1,cv2.LINE_AA)
    q=cv2.GaussianBlur(q,(0,0),blur/4); q=cv2.GaussianBlur(q,(0,0),blur/4); return cv2.resize(q,(BW,BH))
def ell(d,cx,cy,rx,ry,fill=None,outline=None,w=0): d.ellipse([*P(cx-rx,cy-ry),*P(cx+rx,cy+ry)],fill=fill,outline=outline,width=int(w*K))
def rect(d,x0,y0,x1,y1,fill,outline=None,w=0): d.rectangle([*P(x0,y0),*P(x1,y1)],fill=fill,outline=outline,width=int(w*K))
def poly(d,pts,fill): d.polygon(Ls(pts),fill=fill)
def line(d,pts,fill,w): d.line(Ls(pts),fill=fill,width=max(1,int(w*K)),joint='curve')
def limb(d,a,b,col,w): line(d,[a,b],col,w); ell(d,a[0],a[1],w/2,w/2,col); ell(d,b[0],b[1],w/2,w/2,col)
def shade(c,f): return tuple(max(0,min(255,int(v*f))) for v in c[:3])
# ---------------- sky / time of day
SKIES={'day':[(-100,(64,132,220)),(900,(140,195,240)),(1500,(255,228,185))],
 'morning':[(-100,(120,170,230)),(800,(255,200,170)),(1400,(255,230,190))],
 'sunset':[(-100,(80,60,140)),(500,(200,90,120)),(1000,(255,160,90)),(1400,(255,200,140))],
 'night':[(-100,(6,10,30)),(900,(22,32,70)),(1500,(40,50,90))]}
def sky(time,seed=1):
    im=grad(SKIES.get(time,SKIES['day'])); d=ImageDraw.Draw(im); g=[]
    if time=='night':
        r=random.Random(seed)
        for _ in range(200):
            x,y=r.uniform(-50,W+50),r.uniform(-90,1000); s=r.choice([1,1,1.5,2.2]); c=r.randint(150,255); ell(d,x,y,s,s,(c,c,min(255,c+20)))
        ell(d,820,380,80,80,(250,244,220)); g=[(820,380,300,(150,170,230),.8)]
    elif time=='sunset': g=[(540,980,420,(255,170,90),.9),(540,980,150,(255,230,180),.9)]; ell(d,540,980,110,110,(255,225,170))
    else: g=[(860,330,250,(255,240,200),.75)]; ell(d,860,330,65,65,(255,250,230))
    return im,d,g
def dimc(c,time):
    f={'night':0.38,'sunset':0.8}.get(time,1.0); return shade(c,f)
# ---------------- characters
SKIN=(196,134,92); FACE=(214,160,118)
KINDS={'girl':dict(h=520,cloth=(236,72,128),hair=(25,18,20)),'boy':dict(h=530,cloth=(60,140,220),hair=(25,18,20)),
 'woman':dict(h=640,cloth=(200,50,90),hair=(25,18,20)),'man':dict(h=700,cloth=(52,110,200),hair=(25,18,20)),
 'oldman':dict(h=680,cloth=(240,232,212),hair=(238,238,238)),'oldwoman':dict(h=630,cloth=(236,228,210),hair=(200,200,200))}
def figure(d,x,y,kind='man',h=None,cloth=None,pose='stand',expr='happy',back=False,rh=None,lh=None,dim=1.0,mustache=True):
    kd=KINDS[kind]; h=h or kd['h']; cloth=tuple(cloth or kd['cloth']); hair=kd['hair']; u=h/10
    C=lambda c:A4(shade(c,dim)); child=kind in('girl','boy'); old=kind.startswith('old'); fem=kind in('girl','woman','oldwoman')
    hr=(1.25 if child else 0.85)*u
    sh_y=y-(6.3 if child else 7.2 if kind=='man' else 7.0)*u; head_y=y-(7.9 if child else 8.3 if kind=='man' else 8.15)*u
    hip=y-(2.6 if kind=='girl' else 3.0 if kind=='boy' else 4.0 if kind=='man' else 3.0)*u
    sw=(1.0 if child else 1.15 if fem else 1.25)*u
    # pose -> hands
    lsh=(x-sw*0.92,sh_y+0.35*u); rsh=(x+sw*0.92,sh_y+0.35*u)
    P_={'stand':((x-sw*1.05,hip-0.2*u),(x+sw*1.05,hip-0.2*u)),'wave':((x-sw*1.05,hip-0.2*u),(x+sw*1.9,head_y-0.6*u)),
        'raise':((x-sw*1.9,head_y-1.4*u),(x+sw*1.9,head_y-1.4*u)),'hold':((x-0.55*u,sh_y+2.2*u),(x+0.55*u,sh_y+2.2*u)),
        'point':((x-sw*1.05,hip-0.2*u),(x+sw*3.0,sh_y+0.6*u)),'pray':((x-0.15*u,sh_y+1.2*u),(x+0.15*u,sh_y+1.2*u)),
        'facepalm':((x-sw*1.05,hip-0.2*u),(x+0.4*hr,head_y+0.1*hr)),'think':((x-sw*1.05,hip-0.2*u),(x+0.2*hr,head_y+1.05*hr))}
    l,r=P_.get(pose,P_['stand']); lh=tuple(lh) if lh else l; rh=tuple(rh) if rh else r
    # legs/feet
    legc={'girl':SKIN,'boy':SKIN,'man':(55,58,70),'oldman':(236,232,222)}.get(kind)
    if kind in('woman','oldwoman'):
        for sx in (-1,1): ell(d,x+sx*0.5*u,y-0.2*u,0.45*u,0.22*u,C((60,40,30)))
    else:
        for sx in (-1,1):
            rect(d,x+sx*0.45*u-0.27*u,hip-0.2*u,x+sx*0.45*u+0.27*u,y-0.3*u,C(legc))
            ell(d,x+sx*0.5*u,y-0.25*u,0.45*u,0.25*u,C((40,30,30) if kind!='oldman' else (120,80,50)))
    # body
    dark=shade(cloth,0.8)
    if kind=='girl': poly(d,[(x-sw,sh_y),(x+sw,sh_y),(x+1.7*u,hip),(x-1.7*u,hip)],C(cloth)); rect(d,x-1.75*u,hip-0.35*u,x+1.75*u,hip,C(dark))
    elif kind=='boy':
        poly(d,[(x-sw,sh_y),(x+sw,sh_y),(x+1.05*u,hip-0.9*u),(x-1.05*u,hip-0.9*u)],C(cloth)); rect(d,x-1.1*u,hip-0.95*u,x+1.1*u,hip+0.3*u,C((40,50,90)))
    elif kind=='man': poly(d,[(x-sw,sh_y),(x+sw,sh_y),(x+1.05*u,hip),(x-1.05*u,hip)],C(cloth)); poly(d,[(x-0.3*u,sh_y),(x+0.3*u,sh_y),(x,sh_y+0.6*u)],C((230,236,245)))
    elif kind=='oldman':
        poly(d,[(x-sw,sh_y),(x+sw,sh_y),(x+1.3*u,hip),(x-1.3*u,hip)],C(cloth))
        poly(d,[(x-sw-0.1*u,sh_y-0.1*u),(x+sw+0.1*u,sh_y-0.1*u),(x+sw+0.25*u,sh_y+2.3*u),(x,sh_y+1.2*u),(x-sw-0.25*u,sh_y+2.3*u)],C((150,95,55)))
    else:  # saree
        bord=(230,180,40) if kind=='woman' else (180,60,60)
        poly(d,[(x-sw,sh_y),(x+sw,sh_y),(x+1.0*u,sh_y+2.6*u),(x+1.6*u,y-0.2*u),(x-1.6*u,y-0.2*u),(x-1.0*u,sh_y+2.6*u)],C(cloth))
        rect(d,x-1.6*u,y-0.6*u,x+1.6*u,y-0.25*u,C(bord))
        poly(d,[(x-sw,sh_y-0.05*u),(x-sw+0.7*u,sh_y-0.05*u),(x+1.25*u,sh_y+3.2*u),(x+0.6*u,sh_y+3.4*u)],C(dark))
        line(d,[(x-sw+0.35*u,sh_y),(x+0.95*u,sh_y+3.3*u)],C(bord),0.18*u)
    armc=cloth if kind not in('oldman',) else (232,222,200)
    if kind in('woman','oldwoman','girl','boy'): armc_low=SKIN
    else: armc_low=armc
    for s,hp in ((lsh,lh),(rsh,rh)):
        el=((s[0]+hp[0])/2+(0.15*u if hp[0]>s[0] else -0.15*u),(s[1]+hp[1])/2+0.25*u)
        limb(d,s,el,C(armc),0.5*u); limb(d,el,hp,C(armc_low),0.42*u); ell(d,hp[0],hp[1],0.3*u,0.3*u,C(SKIN))
    rect(d,x-0.25*u,head_y+hr*0.6,x+0.25*u,sh_y+0.1*u,C(SKIN))
    info=dict(x=x,h=h,head=(x,head_y),hr=hr,lh=lh,rh=rh,kind=kind,dim=dim,back=back)
    # hair behind
    if kind=='oldman' and not back: ell(d,x,head_y-0.15*u,hr*1.05,hr*1.02,C(hair))
    if kind=='girl':
        for sx in (-1,1): ell(d,x+sx*hr*1.05,head_y+0.2*hr,0.4*hr,0.55*hr,C(hair)); ell(d,x+sx*hr*1.1,head_y-0.25*hr,0.22*hr,0.18*hr,C((230,40,60)))
    if kind in('woman','oldwoman'): ell(d,x,head_y-0.95*hr,0.55*hr,0.42*hr,C(hair))
    if not back:
        for sx in (-1,1): ell(d,x+sx*hr*0.97,head_y+0.12*hr,0.15*hr,0.21*hr,C(shade(FACE,0.93)))
    ell(d,x,head_y,hr,hr*1.05,C(FACE))
    if back: ell(d,x,head_y-0.05*hr,hr*1.04,hr*1.04,C(hair)); return info
    if kind=='girl': d.chord([*P(x-hr*1.05,head_y-hr*1.15),*P(x+hr*1.05,head_y+hr*0.6)],180,360,fill=C(hair)); rect(d,x-hr*0.9,head_y-0.45*hr,x+hr*0.9,head_y-0.25*hr,C(hair))
    elif kind in('boy','man'): d.chord([*P(x-hr*1.08,head_y-hr*1.25),*P(x+hr*1.08,head_y+hr*0.4)],180,360,fill=C(hair))
    elif kind in('woman','oldwoman'):
        d.chord([*P(x-hr*1.08,head_y-hr*1.2),*P(x+hr*1.08,head_y+hr*0.5)],180,360,fill=C(hair))
        line(d,[(x,head_y-1.05*hr),(x,head_y-0.45*hr)],C(shade(hair,1.4) if kind=='woman' else (230,230,230)),0.05*hr)
    else: d.chord([*P(x-hr*1.0,head_y-hr*1.1),*P(x+hr*1.0,head_y+hr*0.2)],200,340,fill=C(hair))
    if not old: d.arc([*P(x-hr*0.8,head_y-hr*1.05),*P(x+hr*0.6,head_y+hr*0.2)],215,270,fill=A4(shade(hair,2.2),170),width=max(1,int(0.06*hr*K)))
    ey=head_y+0.05*hr; ex=0.38*hr; mouth=(x,ey+0.42*hr)
    info.update(eyes=[(x-ex,ey),(x+ex,ey)],mouth=mouth)
    # brows
    bc=C(shade(hair,0.9) if not old else (170,170,170))
    for sx in (-1,1):
        if expr in('sad','cry'): line(d,[(x+sx*(ex-0.18*hr),ey-0.2*hr),(x+sx*(ex+0.16*hr),ey-0.3*hr)],bc,0.06*hr)
        elif expr in('surprised',): line(d,[(x+sx*(ex-0.16*hr),ey-0.36*hr),(x+sx*(ex+0.16*hr),ey-0.36*hr)],bc,0.06*hr)
        elif expr=='angry': line(d,[(x+sx*(ex-0.18*hr),ey-0.3*hr),(x+sx*(ex+0.16*hr),ey-0.2*hr)],bc,0.07*hr)
    for sx in (-1,1):
        if expr=='closed': line(d,[(x+sx*ex-0.12*hr,ey),(x+sx*ex+0.12*hr,ey)],C((30,20,20)),0.06*hr)
        else:
            ell(d,x+sx*ex,ey,0.17*hr,0.19*hr,C((252,250,246)))
            ell(d,x+sx*ex+0.02*hr,ey+0.02*hr,0.115*hr,0.135*hr,C((70,42,28)))
            ell(d,x+sx*ex+0.02*hr,ey+0.02*hr,0.065*hr,0.075*hr,C((18,12,12)))
            ell(d,x+sx*ex+0.06*hr,ey-0.04*hr,0.04*hr,0.04*hr,C((255,255,255)))
            d.arc([*P(x+sx*ex-0.18*hr,ey-0.21*hr),*P(x+sx*ex+0.18*hr,ey+0.17*hr)],200,340,fill=C((35,22,20)),width=max(1,int(0.035*hr*K)))
            if fem: line(d,[(x+sx*(ex+0.14*hr),ey-0.12*hr),(x+sx*(ex+0.23*hr),ey-0.19*hr)],C((35,22,20)),0.03*hr)
    if child or kind=='woman':
        for sx in (-1,1): ell(d,x+sx*0.6*hr,ey+0.35*hr,0.15*hr,0.09*hr,A4(shade((240,120,120),dim),150))
    d.arc([*P(x-0.07*hr,ey+0.12*hr),*P(x+0.07*hr,ey+0.3*hr)],330,90,fill=C(shade(FACE,0.72)),width=max(1,int(0.035*hr*K)))
    mc=C((120,40,40))
    if expr in('sad','cry'): d.arc([*P(x-0.24*hr,ey+0.42*hr),*P(x+0.24*hr,ey+0.72*hr)],200,340,fill=mc,width=int(0.06*hr*K))
    elif expr=='surprised': ell(d,x,ey+0.45*hr,0.1*hr,0.14*hr,mc)
    elif expr in('neutral','angry'): line(d,[(x-0.18*hr,ey+0.48*hr),(x+0.18*hr,ey+0.48*hr)],mc,0.06*hr)
    else: d.arc([*P(x-0.28*hr,ey+0.18*hr),*P(x+0.28*hr,ey+0.55*hr)],20,160,fill=mc,width=int(0.07*hr*K))
    if kind in('woman','oldwoman'): ell(d,x,ey-0.3*hr,0.06*hr,0.06*hr,C((210,30,40)))
    if kind=='man' and mustache: rect(d,x-0.3*hr,ey+0.3*hr,x+0.3*hr,ey+0.4*hr,C((30,22,20)))
    if kind=='oldman':
        d.chord([*P(x-hr*0.95,ey-0.2*hr),*P(x+hr*0.95,head_y+hr*1.55)],0,180,fill=C(hair))
        d.arc([*P(x-0.28*hr,ey+0.18*hr),*P(x+0.28*hr,ey+0.55*hr)],20,160,fill=C((150,90,80)),width=int(0.07*hr*K))
    if old:
        for sx in (-1,1): ell(d,x+sx*ex,ey,0.24*hr,0.22*hr,None,C((60,50,40)),0.06*hr)
        line(d,[(x-ex+0.24*hr,ey),(x+ex-0.24*hr,ey)],C((60,50,40)),0.05*hr)
    return info
# ---------------- props
def kite_static(d,cx,cy,s,col=(230,40,60),ang=0):
    pts=[(0,-1.25*s),(0.85*s,0),(0,1.1*s),(-0.85*s,0)]; c,sn=math.cos(ang),math.sin(ang); R=lambda p:(cx+p[0]*c-p[1]*sn,cy+p[0]*sn+p[1]*c)
    poly(d,[R(p) for p in pts],A4(col)); line(d,[R(pts[0]),R(pts[2])],A4((90,60,30)),0.05*s); line(d,[R(pts[1]),R(pts[3])],A4((90,60,30)),0.05*s)
def prop(d,p,dim=1.0):
    t=p['type']; x,y=p['x'],p['y']; s=p.get('s',60); col=tuple(p.get('color',(200,60,60))); C=lambda c:A4(shade(c,dim))
    if t=='kite': kite_static(d,x,y,s,shade(col,dim),p.get('ang',0))
    elif t=='book': rect(d,x-s*.7,y-s*.5,x+s*.7,y+s*.5,C(col)); rect(d,x-s*.62,y-s*.42,x+s*.62,y+s*.42,C((250,245,230))); line(d,[(x,y-s*.42),(x,y+s*.42)],C((150,140,120)),3)
    elif t=='bag': rect(d,x-s*.6,y-s*.7,x+s*.6,y+s*.7,C(col)); rect(d,x-s*.45,y-s*.1,x+s*.45,y+s*.4,C(shade(col,.8))); d.arc([*P(x-s*.35,y-s*1.05),*P(x+s*.35,y-s*.55)],180,360,fill=C((60,40,30)),width=int(s*.08*K))
    elif t=='cycle':
        for cx in (x-s*1.1,x+s*1.1): ell(d,cx,y,s*.75,s*.75,None,C((40,40,45)),s*.09)
        line(d,[(x-s*1.1,y),(x-s*.2,y-s*.9),(x+s*.6,y-s*.9),(x+s*1.1,y),(x+s*.1,y),(x-s*.2,y-s*.9)],C(col),s*.09); line(d,[(x+s*.6,y-s*.9),(x+s*.5,y-s*1.25),(x+s*.8,y-s*1.25)],C((40,40,45)),s*.08)
        line(d,[(x-s*.25,y-s*1.0),(x-s*.45,y-s*1.0)],C((40,40,45)),s*.12)
    elif t=='lantern':
        rect(d,x-s*.45,y-s*.8,x+s*.45,y+s*.6,C((40,30,20))); rect(d,x-s*.32,y-s*.62,x+s*.32,y+s*.48,C((255,214,120)))
    elif t=='trophy':
        d.chord([*P(x-s*.6,y-s*1.4),*P(x+s*.6,y-s*.2)],0,180,fill=C((240,190,40))); rect(d,x-s*.1,y-s*.8,x+s*.1,y-s*.2,C((220,170,30))); rect(d,x-s*.45,y-s*.2,x+s*.45,y,C((120,80,40)))
    elif t=='letter': rect(d,x-s*.8,y-s*.5,x+s*.8,y+s*.5,C((250,245,230)),C((180,160,130)),2); line(d,[(x-s*.8,y-s*.5),(x,y+s*.1),(x+s*.8,y-s*.5)],C((180,160,130)),2)
    elif t=='phone': rect(d,x-s*.3,y-s*.55,x+s*.3,y+s*.55,C((30,30,35))); rect(d,x-s*.24,y-s*.45,x+s*.24,y+s*.4,C((120,180,240)))
    elif t=='flowers':
        for i,(dx,dy) in enumerate([(-.3,-.3),(.3,-.35),(0,-.6),(-.1,-.05),(.25,0)]): ell(d,x+dx*s,y+dy*s,s*.2,s*.2,C([(240,80,120),(255,200,60),(250,120,40)][i%3]))
        line(d,[(x,y+s*.1),(x,y+s*.8)],C((60,140,60)),s*.08)
    elif t=='pot': ell(d,x,y,s*.6,s*.55,C((180,90,50))); rect(d,x-s*.25,y-s*.75,x+s*.25,y-s*.45,C((170,85,45)))
    elif t=='cot':
        rect(d,x-s*2,y-s*.9,x+s*2,y-s*.7,C((120,80,45)))
        for lx in (x-s*1.9,x+s*1.9): rect(d,lx-s*.08,y-s*.7,lx+s*.08,y,C((110,70,40)))
        for i in range(9): line(d,[(x-s*1.9+i*s*.45,y-s*.88),(x-s*1.7+i*s*.45,y-s*.72)],C((220,200,150)),3)
    elif t=='table':
        rect(d,x-s*2,y-s*1.4,x+s*2,y-s*1.25,C((140,95,55)))
        for lx in (x-s*1.8,x+s*1.8): rect(d,lx-s*.1,y-s*1.25,lx+s*.1,y,C((120,80,45)))
    elif t=='chair': rect(d,x-s*.6,y-s*1.6,x-s*.45,y,C((120,80,45))); rect(d,x-s*.6,y-s*.8,x+s*.6,y-s*.65,C((140,95,55))); rect(d,x+s*.45,y-s*.65,x+s*.6,y,C((120,80,45)))
    elif t=='plant': rect(d,x-s*.4,y-s*.6,x+s*.4,y,C((190,90,50))); [ell(d,x+dx*s,y-s*.9+dy*s,s*.35,s*.35,C((60,150,70))) for dx,dy in((-.3,0),(.3,.05),(0,-.35))]
    elif t=='stall':
        rect(d,x-s*2.2,y-s*1.5,x+s*2.2,y,C((140,90,55))); rect(d,x-s*2.3,y-s*1.6,x+s*2.3,y-s*1.4,C((110,70,40)))
        rect(d,x-s*2.1,y-s*4,x-s*1.95,y-s*1.5,C((100,65,40))); rect(d,x+s*1.95,y-s*4,x+s*2.1,y-s*1.5,C((100,65,40)))
        poly(d,[(x-s*2.6,y-s*4),(x+s*2.6,y-s*4),(x+s*2.3,y-s*3.4),(x-s*2.3,y-s*3.4)],C(col))
        ell(d,x-s*.8,y-s*1.75,s*.5,s*.2,C((60,60,65))); rect(d,x-s*1.2,y-s*2.3,x-s*.4,y-s*1.75,C((170,170,175)))
        for i in range(4): rect(d,x+s*.2+i*s*.42,y-s*1.95,x+s*.5+i*s*.42,y-s*1.55,C((250,245,235)))
    elif t=='sign':
        w_=p.get('w',2.4); h_=p.get('h',.6); rect(d,x-s*w_,y-s*h_,x+s*w_,y+s*h_,C(col),C((60,40,30)),4)
        if p.get('legs'): [rect(d,lx-6,y+s*h_,lx+6,y+s*h_+p['legs'],C((90,60,40))) for lx in (x-s*w_*.8,x+s*w_*.8)]
        if p.get('text'):
            f=ImageFont.truetype(FB,int(p.get('fs',s*.42)*K),layout_engine=ImageFont.Layout.RAQM)
            d.multiline_text(P(x,y),p['text'],font=f,anchor='mm',align='center',spacing=int(8*K),fill=C(tuple(p.get('tcolor',(255,255,255)))),language='hi')
    elif t=='lamp':  # street lamp
        rect(d,x-s*.08,y-s*6,x+s*.08,y,C((60,60,65))); line(d,[(x,y-s*6),(x+s*.8,y-s*6.2)],C((60,60,65)),s*.14); ell(d,x+s*.85,y-s*6.05,s*.3,s*.18,C((255,240,190)))
    elif t=='hammer':
        line(d,[(x,y),(x+s*.15,y-s*1.3)],C((150,100,60)),s*.12); poly(d,[(x-s*.25,y-s*1.25),(x+s*.5,y-s*1.4),(x+s*.55,y-s*1.15),(x-s*.2,y-s*1.0)],C((90,90,100)))
    elif t=='rocks':
        r=random.Random(int(x))
        for i in range(9): ell(d,x+r.uniform(-1.2,1.2)*s,y-r.uniform(0,.6)*s,s*r.uniform(.25,.45),s*r.uniform(.18,.3),C(r.choice([(140,120,100),(110,92,78),(170,150,125)])))
    elif t=='medal': ell(d,x,y,s*.4,s*.4,C((240,190,40))); line(d,[(x-s*.3,y-s*1.2),(x,y-s*.4),(x+s*.3,y-s*1.2)],C((220,40,60)),s*.12)
    elif t=='tiffin':
        for i in range(3): rect(d,x-s*.45,y-s*(.4+i*.4),x+s*.45,y-s*(i*.4)-2,C((190,195,205)))
    elif t=='bat': line(d,[(x,y),(x+s*.3,y-s*1.8)],C((220,190,130)),s*.25)
    elif t=='ball': ell(d,x,y,s*.2,s*.2,C((200,30,40)))
    elif t=='frame': rect(d,x-s,y-s*.75,x+s,y+s*.75,C((120,80,45))); rect(d,x-s*.85,y-s*.6,x+s*.85,y+s*.6,C((230,220,200))); ell(d,x,y-s*.1,s*.25,s*.25,C((170,120,90))); d.chord([*P(x-s*.45,y+s*.1),*P(x+s*.45,y+s*.9)],180,360,fill=C((90,120,170)))
    return
# ---------------- backgrounds (outdoor use sky; return bg image, glow spots, ground y, fg-draw fn)
def house(d,x,y,w,h,col,seed=0,lit=False,tank=False):
    r=random.Random(seed); rect(d,x,y-h,x+w,y,col); rect(d,x-6,y-h-14,x+w+6,y-h,A4(shade(col,.85)))
    for wx in range(int(x+20),int(x+w-40),70):
        for wy in range(int(y-h+40),int(y-50),90):
            if r.random()<0.75: rect(d,wx,wy,wx+34,wy+44,A4((255,215,130)) if (lit and r.random()<.6) else A4((70,90,120)))
    if tank: rect(d,x+w*0.6,y-h-70,x+w*0.6+60,y-h-14,A4((40,40,45)))
def town_row(d,y,seed,scale=1.0,time='day'):
    r=random.Random(seed); x=-80; pal=[(240,170,120),(250,210,130),(170,200,230),(230,140,150),(200,220,170),(245,235,215),(190,160,220)]
    while x<W+80:
        w=r.randint(150,260)*scale; h=r.randint(160,330)*scale; house(d,x,y,w,h,A4(dimc(r.choice(pal),time)),r.randint(0,999),lit=time=='night',tank=r.random()<.4); x+=w+r.randint(-10,20)
def tree(d,x,y,h,col,trunk=(90,60,40)):
    rect(d,x-h*.05,y-h*.45,x+h*.05,y,A4(trunk)); r=random.Random(int(x*7+y))
    for i in range(8):
        cx=x+r.uniform(-.25,.25)*h; cy=y-h*.55-r.uniform(0,.35)*h; rr=h*r.uniform(.15,.24); ell(d,cx,cy,rr,rr,A4(shade(col,r.uniform(.85,1.15))))
def hut(d,x,y,w,h,time,seed=0):
    wall=dimc((200,140,90),time); roof=dimc((150,110,60),time); rect(d,x,y-h,x+w,y,A4(wall))
    poly(d,[(x-w*.15,y-h),(x+w/2,y-h-h*.75),(x+w*1.15,y-h)],A4(roof))
    for i in range(6): line(d,[(x-w*.1+i*w*.25,y-h),(x+w/2,y-h-h*.72)],A4(shade(roof,.8)),2)
    rect(d,x+w*.18,y-h*.62,x+w*.42,y,A4(dimc((90,60,40),time))); rect(d,x+w*.6,y-h*.7,x+w*.84,y-h*.45,A4((255,200,110) if time=='night' else dimc((70,50,40),time)))
def outdoor(kind,time,seed):
    im,d,g=sky(time,seed); gy=1700; dc=lambda c:dimc(c,time)
    if kind=='village':
        for x in range(-60,W+100,140): tree(d,x,1240,random.Random(x+seed).randint(140,230),dc((90,140,80)))
        poly(d,[(-100,1230),(W+100,1220),(W+100,2100),(-100,2100)],dc((170,160,100)))
        for i,x in enumerate([60,420,780]): hut(d,x,1480+i*10,260,230,time,i)
        poly(d,[(380,2100),(500,1500),(640,1500),(800,2100)],dc((200,170,120))); gy=1760
    elif kind=='town':
        town_row(d,1380,seed,0.6,time); town_row(d,1600,seed+1,0.9,time); rect(d,-100,1600,W+100,2100,dc((110,110,120)))
        for x in range(-60,W+100,200): rect(d,x,1840,x+110,1856,dc((240,240,240)))
        rect(d,-100,1600,W+100,1640,dc((180,175,165))); gy=1750
    elif kind=='street':
        r=random.Random(seed); x=-80; pal=[(230,90,60),(60,150,200),(240,190,60),(90,170,90),(200,80,140)]
        while x<W+80:
            w=r.randint(220,300); c=r.choice(pal); rect(d,x,1050,x+w,1560,A4(dc((235,220,195)))); rect(d,x+20,1300,x+w-20,1560,A4(dc((60,50,50))))
            poly(d,[(x+5,1260),(x+w-5,1260),(x+w+15,1330),(x-15,1330)],A4(dc(c))); rect(d,x+40,1120,x+w-40,1200,A4(dc(shade(c,.9))))
            for i in range(4): rect(d,x+40+i*55,1400,x+80+i*55,1440,A4(dc(r.choice(pal))))
            x+=w+12
        rect(d,-100,1560,W+100,1610,dc((180,175,165))); rect(d,-100,1610,W+100,2100,dc((95,95,105))); gy=1760
    elif kind=='field':
        poly(d,[(-100,1150),(300,1080),(700,1120),(W+100,1060),(W+100,1300),(-100,1300)],dc((110,150,110)))
        rect(d,-100,1260,W+100,2100,dc((150,190,80)))
        for i in range(14): line(d,[(540+(i-7)*25,1270),(i*110-260,2100)],dc((120,160,60)),8)
        for x in (120,950): tree(d,x,1290,260,dc((70,130,70)))
        gy=1780
    elif kind=='terrace':
        town_row(d,1380,seed,0.55,time); gy=1720
    elif kind=='river':
        poly(d,[(-100,1000),(W+100,980),(W+100,1060),(-100,1080)],dc((110,150,110)))
        for x in range(-40,W+60,95): tree(d,x,1050,random.Random(x).randint(80,130),dc((70,130,80)))
        poly(d,[(-100,1060),(W+100,1040),(W+100,1340),(-100,1360)],dc((70,140,200)))
        for i in range(10): line(d,[(-100,1080+i*28),(W+100,1070+i*28)],dc((90,160,215)),2)
        poly(d,[(-100,1340),(W+100,1320),(W+100,2100),(-100,2100)],dc((120,180,80))); gy=1760
    elif kind=='bridge':
        for x in range(-60,W+100,160): tree(d,x,1090,random.Random(x+3).randint(90,150),dc((90,60,90)) if time=='sunset' else dc((80,130,80)))
        rect(d,-100,1100,W+100,2100,dc((110,150,200)) if time!='sunset' else (230,140,110)); gy=1290
    elif kind=='school':
        rect(d,-100,1450,W+100,2100,dc((200,180,140)))
        rect(d,60,820,1020,1450,dc((245,215,160))); rect(d,40,790,1040,830,dc((200,90,60)))
        for r_ in range(2):
            for c_ in range(6): rect(d,110+c_*150,900+r_*240,190+c_*150,1020+r_*240,dc((90,120,160)))
        rect(d,460,1200,620,1450,dc((120,70,50))); rect(d,300,840,780,900,dc((250,250,245)))
        rect(d,960,450,972,1450,dc((150,150,155)))
        for i,c in enumerate([(255,153,51),(255,255,255),(19,136,8)]): rect(d,972,460+i*40,1100,500+i*40,dc(c))
        ell(d,1036,520,14,14,None,dc((0,0,128)),3); gy=1760
    elif kind=='station':
        rect(d,-100,1000,W+100,1500,dc((150,60,50)))
        for x in range(-60,W+60,190): rect(d,x+20,1080,x+150,1200,dc((180,210,230))); 
        rect(d,-100,1260,W+100,1290,dc((240,200,60))); rect(d,-100,1500,W+100,1540,dc((60,60,60)))
        rect(d,-100,1540,W+100,2100,dc((175,170,160))); rect(d,-100,1540,W+100,1560,dc((240,200,60)))
        rect(d,-100,700,W+100,740,dc((120,90,70)))
        for x in range(0,W+60,300): rect(d,x,740,x+20,1000,dc((100,80,60)))
        gy=1780
    elif kind in('hill','hillwork','hillcut'):
        poly(d,[(-100,1250),(W+100,1230),(W+100,1560),(-100,1560)],dc((150,160,110)))
        for x in range(-40,W+60,120): tree(d,x,1260,random.Random(x+seed).randint(70,120),dc((90,130,80)))
        gap={'hill':0,'hillwork':70,'hillcut':230}[kind]; rc=dc((140,120,100)); rd=dc((110,92,78)); rl=dc((170,150,125))
        L=[(-100,1560),(-100,900),(60,780),(200,640),(330,560),(430,520),(540-gap/2,500+gap*.6),(540-gap/2*1.25,1560)]
        R=[(540+gap/2*1.25,1560),(540+gap/2,500+gap*.6),(650,520),(760,580),(880,660),(1000,760),(W+100,880),(W+100,1560)]
        if gap==0: L=L[:6]+[(540,480)]+R[2:]; poly(d,L,rc); halves=[L]
        else: poly(d,L,rc); poly(d,R,rc); halves=[L,R]
        r=random.Random(seed+5)
        for _ in range(60):
            x=r.uniform(-60,W+60); y=r.uniform(620,1520); s=r.uniform(30,90)
            if gap and abs(x-540)<gap*0.75: continue
            if y<560+abs(x-540)*0.55: continue
            poly(d,[(x-s,y),(x-s*.3,y-s*.6),(x+s*.7,y-s*.4),(x+s,y+s*.2),(x,y+s*.4)],r.choice([rd,rl]))
        if gap:
            poly(d,[(540-gap/2*1.25,1560),(540+gap/2*1.25,1560),(540+gap/2,1250),(540-gap/2,1250)],dc((200,170,120)))
            for sx in (-1,1): line(d,[(540+sx*gap/2,500+gap*.6),(540+sx*gap/2*1.25,1560)],rd,6)
        else:
            line(d,[(200,1560),(320,1350),(260,1150),(400,950),(470,700)],dc((190,165,120)),14)
        poly(d,[(-100,1540),(W+100,1540),(W+100,2100),(-100,2100)],dc((190,160,115)))
        if gap: poly(d,[(540-gap/2*1.25,1540),(540+gap/2*1.25,1540),(540+gap*2.6,2100),(540-gap*2.6,2100)],dc((215,185,135)))
        if kind=='hillwork':
            for _ in range(14): x=540+r.uniform(-260,260); y=r.uniform(1560,1700); s=r.uniform(14,34); ell(d,x,y,s,s*.7,r.choice([rd,rl]))
        gy=1780
    else: gy=1720
    if kind in('bridge',) and time=='sunset': pass
    return im,g,gy
WINDOWS={'room':(640,620,960,1000),'kitchen':(780,640,1010,960),'office':(120,560,960,1060)}
WALLS={'room':(236,214,180),'kitchen':(240,230,200),'classroom':(190,215,200),'hospital':(220,235,240),'office':(225,225,230)}
def indoor(kind,time,seed):
    wall=WALLS[kind]; im=grad([(-100,shade(wall,1.02)),(1500,shade(wall,.92))]); d=ImageDraw.Draw(im); g=[]
    floor={'room':(170,120,80),'kitchen':(150,140,130),'classroom':(160,140,120),'hospital':(200,205,210),'office':(130,120,110)}[kind]
    rect(d,-100,1480,W+100,2100,floor); rect(d,-100,1470,W+100,1490,shade(floor,.8))
    for i in range(10): line(d,[(i*140-200,2100),(540+(i-5)*60,1490)],shade(floor,.9),3)
    skyc={'day':(150,200,245),'morning':(255,210,170),'sunset':(250,150,100),'night':(20,30,60)}.get(time,(150,200,245))
    def window(x0,y0,x1,y1):
        rect(d,x0-14,y0-14,x1+14,y1+14,(130,90,60)); rect(d,x0,y0,x1,y1,skyc)
        if time=='night': ell(d,x1-70,y0+70,28,28,(250,244,220))
        else: tree(d,x0+60,y1,180,shade((80,150,80),.9 if time!='sunset' else .7))
        line(d,[((x0+x1)/2,y0),((x0+x1)/2,y1)],(130,90,60),10); line(d,[(x0,(y0+y1)/2),(x1,(y0+y1)/2)],(130,90,60),10)
    if kind=='room':
        window(640,620,960,1000); prop(d,dict(type='frame',x=250,y=760,s=90)); prop(d,dict(type='cot',x=260,y=1560,s=110))
    elif kind=='kitchen':
        for yy in range(1100,1470,60):
            for xx in range(-60,W+60,60): rect(d,xx,yy,xx+56,yy+56,shade(wall,.97),shade(wall,.85),1)
        rect(d,80,1250,700,1470,(150,110,70)); rect(d,140,1180,420,1250,(70,70,75)); ell(d,280,1150,90,40,(110,110,115))
        rect(d,80,700,700,720,(130,90,60))
        for i in range(6): rect(d,110+i*95,600,170+i*95,700,[(220,180,60),(200,80,60),(240,240,230)][i%3])
        window(780,640,1010,960)
    elif kind=='classroom':
        rect(d,120,620,960,1100,(40,80,60)); rect(d,100,600,980,620,(140,100,60)); rect(d,100,1100,980,1125,(140,100,60))
        for i in range(4): line(d,[(200,720+i*90),(200+random.Random(i+seed).randint(300,650),720+i*90)],(230,235,225),5)
        for x in (60,700): rect(d,x,1560,x+320,1600,(150,100,60)); rect(d,x+20,1600,x+40,1760,(120,80,45)); rect(d,x+280,1600,x+300,1760,(120,80,45))
    elif kind=='hospital':
        rect(d,600,1260,1040,1330,(240,240,245)); rect(d,600,1330,1040,1380,(150,170,190)); rect(d,620,1380,640,1480,(140,140,150)); rect(d,1000,1380,1020,1480,(140,140,150))
        rect(d,600,1180,700,1270,(255,255,255)); rect(d,960,900,975,1480,(170,170,180)); rect(d,925,920,1010,1040,(220,235,250),(160,170,190),2)
        rect(d,60,560,500,1300,(160,200,210)); [line(d,[(80+i*60,560),(80+i*60,1300)],(140,180,195),4) for i in range(7)]
        rect(d,140,700,330,820,(40,40,50)); line(d,[(150,770),(190,770),(205,730),(225,800),(240,770),(320,770)],(80,230,120),4)
        rect(d,480,400,600,520,(255,255,255),(200,40,40),4); rect(d,525,420,555,500,(220,40,40)); rect(d,500,445,580,475,(220,40,40))
    elif kind=='office':
        window(120,560,960,1060); rect(d,-100,1060,W+100,1080,(200,200,205))
    return im,g,1720
def background(kind,time='day',seed=1):
    if kind in WALLS: return indoor(kind,time,seed)
    if kind=='note':
        im=grad([(-100,(250,215,120)),(2000,(240,185,80))]); d=ImageDraw.Draw(im)
        for i in range(50): r=random.Random(i); line(d,[(r.uniform(0,W),r.uniform(0,H)),(r.uniform(0,W),r.uniform(0,H))],(245,200,110),2)
        return im,[],1800
    if kind=='stage':
        im=grad([(-100,(30,10,20)),(1600,(70,20,30))]); d=ImageDraw.Draw(im)
        for x0 in (-100,880): poly(d,[(x0,-100),(x0+300,-100),(x0+300 if x0<0 else x0,2000),(x0,2000)],(150,20,40))
        rect(d,-100,1450,W+100,1600,(120,80,50)); return im,[(540,1200,500,(255,230,170),.5)],1500
    if kind=='bokeh':
        im=grad([(-100,(20,14,30)),(2000,(50,25,35))]); r=random.Random(seed)
        return im,[(r.uniform(0,W),r.uniform(0,H),r.uniform(40,120),(255,170,80),r.uniform(.3,.7)) for _ in range(26)],1800
    im,g,gy=outdoor(kind,time,seed)
    if kind.startswith('hill') and time=='sunset': g=[(540,380,420,(255,170,90),.55)]+([(540,1000,160,(255,220,170),.6)] if kind=='hillcut' else [])
    return im,g,gy
def foreground(f,kind,time,gy):
    dc=lambda c:A4(dimc(c,time))
    if kind=='terrace':
        y=1460; poly(f,[(-100,y),(W+100,y),(W+100,2100),(-100,2100)],dc((222,196,160)))
        for i in range(-6,14): line(f,[(i*120,y),(i*200-600,2100)],dc((205,178,142)),3)
        rect(f,-100,y-90,W+100,y,dc((238,214,180))); rect(f,-100,y-100,W+100,y-86,dc((205,180,148)))
        rect(f,880,y-230,1010,y-90,dc((60,60,70)))
    if kind=='bridge':
        rect(f,-100,1290,W+100,1340,dc((150,110,90)))
        for x0 in (-140,300,740):
            poly(f,[(x0+380,1340),(x0+440,1340),(x0+440,1700),(x0+380,1700)],dc((130,92,75))); f.arc([*P(x0+20,1340),*P(x0+420,1650)],180,360,fill=dc((130,92,75)),width=40*K)
        rect(f,-100,1210,W+100,1226,dc((120,85,70)))
        for x in range(-80,W+100,60): rect(f,x,1222,x+10,1290,dc((120,85,70)))
# ---------------- dynamic fx (cv2)
def cloud_sprite(w,h,seed):
    r=random.Random(seed); im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    for i in range(9):
        cx=r.uniform(.2,.8)*w; cy=h*.62-r.uniform(0,.25)*h; rr=r.uniform(.12,.22)*w; d.ellipse([cx-rr,cy-rr*.8,cx+rr,cy+rr*.8],fill=(255,255,255,235))
    d.rectangle([w*.15,h*.6,w*.85,h*.78],fill=(255,255,255,235)); im=im.filter(ImageFilter.GaussianBlur(3)); a=np.array(im); return np.ascontiguousarray(a[:,:,[2,1,0,3]])
CLOUDS=[cloud_sprite(420,170,i) for i in range(4)]
def T(A,x,y): return (A[0,0]*(x+OX)+A[0,1]*(y+OY)+A[0,2],A[1,0]*(x+OX)+A[1,1]*(y+OY)+A[1,2])
def ip(p): return (int(round(p[0]*8)),int(round(p[1]*8)))
def put(fr,spr,x,y,alpha=1.0):
    h,w=spr.shape[:2]; x0,y0=int(x-w/2),int(y-h/2); X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(W,x0+w),min(H,y0+h)
    if X1<=X0 or Y1<=Y0: return
    s=spr[Y0-y0:Y1-y0,X0-x0:X1-x0]; a=s[:,:,3:4].astype(np.float32)/255*alpha; roi=fr[Y0:Y1,X0:X1]; fr[Y0:Y1,X0:X1]=(roi*(1-a)+s[:,:,:3]*a).astype(np.uint8)
def fx_clouds(fr,A,t,time):
    if time=='night': return
    for (x0,y,sp,i,sc) in [(100,250,22,0,1),(700,520,16,1,.8),(400,850,26,2,.6)]:
        x=(x0+sp*t)%(W+600)-300; p=T(A,x,y); spr=CLOUDS[i] if sc==1 else cv2.resize(CLOUDS[i],None,fx=sc,fy=sc)
        if time=='sunset': spr=spr.copy(); spr[:,:,:3]=(spr[:,:,:3]*np.array([0.75,0.8,1.0])).astype(np.uint8)
        put(fr,spr,p[0],p[1],0.85)
def fx_birds(fr,A,t,col=(40,35,45)):
    for (x0,y0,vx,ph) in [(-60,600,55,0),(-10,630,55,1),(30,610,55,2)]:
        x=x0+vx*t; y=y0+6*math.sin(t*1.3+ph); f=math.sin(t*9+ph)*10; p=T(A,x,y)
        cv2.polylines(fr,[np.array([ip((p[0]-18,p[1]-f)),ip(p),ip((p[0]+18,p[1]-f))])],False,col,3,cv2.LINE_AA,3)
def kite(fr,A,cx,cy,s,col,ang,t,anchor=None,sag=60,tailc=(255,230,90)):
    c,sn=math.cos(ang),math.sin(ang); R=lambda px,py:T(A,cx+px*c-py*sn,cy+px*sn+py*c)
    pts=[R(0,-1.25*s),R(0.85*s,0),R(0,1.1*s),R(-0.85*s,0)]
    if anchor:
        a=T(A,*anchor); k=R(0,0.15*s); ctrl=((a[0]+k[0])/2+20,(a[1]+k[1])/2+sag)
        q=[ip(((1-u)**2*a[0]+2*(1-u)*u*ctrl[0]+u*u*k[0],(1-u)**2*a[1]+2*(1-u)*u*ctrl[1]+u*u*k[1])) for u in np.linspace(0,1,30)]
        cv2.polylines(fr,[np.array(q)],False,(235,235,240),2,cv2.LINE_AA,3)
    cv2.fillPoly(fr,[np.array([ip(p) for p in pts])],col[::-1],cv2.LINE_AA,3)
    cv2.fillPoly(fr,[np.array([ip(p) for p in [pts[0],pts[1],R(0,0)]])],tuple(int(v*.78) for v in col[::-1]),cv2.LINE_AA,3)
    prev=pts[2]
    for i in range(1,8):
        q=R(math.sin(t*5+i*0.7)*s*0.12*i/3,1.1*s+i*s*0.28); cv2.line(fr,ip(prev),ip(q),(200,200,210),2,cv2.LINE_AA,3); prev=q
        if i%2==0:
            bw=s*0.16; cv2.fillPoly(fr,[np.array([ip((q[0]-bw,q[1]-bw*.6)),ip(q),ip((q[0]-bw,q[1]+bw*.6))]),np.array([ip((q[0]+bw,q[1]-bw*.6)),ip(q),ip((q[0]+bw,q[1]+bw*.6))])],tailc[::-1],cv2.LINE_AA,3)
def fx_kites(fr,A,t):
    for i,(x,y,s,c) in enumerate([(200,380,40,(40,150,240)),(860,300,44,(130,60,200)),(540,560,50,(230,40,60)),(950,760,34,(40,190,110)),(130,820,32,(250,190,30))]):
        kite(fr,A,x+12*math.sin(t*1.1+i),y+10*math.sin(t*1.7+i*2),s,c,0.15*math.sin(t*1.5+i),t+i)
def fx_rain(fr,A,t):
    r=random.Random(7)
    for i in range(160):
        x0=r.uniform(-100,W+100); sp=r.uniform(1400,1900); y=(r.uniform(0,H)+sp*t)%(H+100)-50; x=x0-0.18*y
        cv2.line(fr,ip((x,y)),ip((x-9,y+40)),(220,210,200),2,cv2.LINE_AA,3)
def fx_stars(fr,A,t):
    r=random.Random(3)
    for i in range(50):
        x,y=r.uniform(0,W),r.uniform(0,900); b=0.5+0.5*math.sin(t*r.uniform(1,4)+i)
        if b>0.7: p=T(A,x,y); cv2.circle(fr,ip(p),int(3*8*b),(255,255,255),-1,cv2.LINE_AA,3)
def fx_fireflies(fr,A,t):
    r=random.Random(5)
    for i in range(28):
        x=r.uniform(0,W)+40*math.sin(t*0.7+i); y=r.uniform(900,1800)+30*math.sin(t*0.9+i*2); b=0.5+0.5*math.sin(t*3+i)
        p=T(A,x,y); cv2.circle(fr,ip(p),int(r.uniform(4,7)*8),(int(120*b),int(255*b),int(230*b)),-1,cv2.LINE_AA,3)
def fx_sparkles(fr,A,t,y0=1070,y1=1340):
    r=random.Random(3)
    for i in range(45):
        x=r.uniform(0,W); y=r.uniform(y0,y1); ph=r.uniform(0,6.28); L=r.uniform(14,40); b=0.5+0.5*math.sin(t*3+ph)
        if b>0.55: cv2.line(fr,ip(T(A,x,y)),ip(T(A,x+L,y)),tuple(int(v*(b-0.4)) for v in (235,250,255)),2,cv2.LINE_AA,3)
def fx_motes(fr,A,t):
    r=random.Random(5)
    for i in range(30):
        x=r.uniform(0,W); y=r.uniform(600,1700)-r.uniform(15,40)*t; b=0.5+0.5*math.sin(t*2+i)
        cv2.circle(fr,ip(T(A,x+math.sin(t+i)*20,y)),int(r.uniform(3,7)*8),(int(150*b),int(210*b),int(255*b)),-1,cv2.LINE_AA,3)
def fx_confetti(fr,A,t):
    r=random.Random(9); cols=[(60,60,230),(60,200,250),(80,200,90),(230,120,40),(200,80,200)]
    for i in range(90):
        x=r.uniform(0,W)+30*math.sin(t*2+i); y=(r.uniform(-H,0)+r.uniform(250,450)*t)%(H+100)-50; a=t*4+i
        dx,dy=10*math.cos(a),5*math.sin(a); p=(x,y); cv2.fillPoly(fr,[np.array([ip((x-dx,y-dy)),ip((x+dy,y-dx)),ip((x+dx,y+dy)),ip((x-dy,y+dx))])],cols[i%5],cv2.LINE_AA,3)
def fx_leaves(fr,A,t):
    r=random.Random(11)
    for i in range(18):
        x=r.uniform(0,W)+60*math.sin(t*1.2+i); y=(r.uniform(-H,0)+r.uniform(80,160)*t)%(H+100)-50; a=t*2+i
        cv2.ellipse(fr,ip((x,y)),(14*8,7*8),math.degrees(a),0,360,(40,140,220) if i%2 else (50,110,200),-1,cv2.LINE_AA,3)
FX=dict(clouds=fx_clouds,birds=fx_birds,kites=fx_kites,rain=fx_rain,stars=fx_stars,fireflies=fx_fireflies,sparkles=fx_sparkles,motes=fx_motes,confetti=fx_confetti,leaves=fx_leaves)
