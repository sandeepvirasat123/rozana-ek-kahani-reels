"""Usage: python3 make.py story_part.json OUTDIR   -> renders one reel mp4 (see STORY_FORMAT.md)"""
import json,sys,os,math,random,subprocess,wave,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
import gfx as G
from gfx import W,H,BW,BH,OX,OY
HERE=os.path.dirname(os.path.abspath(__file__)); FPS=30; SR=44100
FB='/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
VOICES={'narrator':('hf_beta',1.0),'girl':('hf_alpha',1.06),'woman':('hf_alpha',1.0),'oldwoman':('hf_alpha',0.9),'boy':('hm_psi',1.08),'man':('hm_psi',0.97),'oldman':('hm_omega',0.9),'man2':('hm_omega',1.0)}
# ---------------- text overlays
def F(s): return ImageFont.truetype(FB,s,layout_engine=ImageFont.Layout.RAQM)
def crop(im):
    a=np.array(im); ys=np.where(a[:,:,3].max(1)>0)[0]; a=a[ys[0]:ys[-1]+1]; return np.ascontiguousarray(a[:,:,[2,1,0,3]])
def txt(text,style):
    if style=='heart':
        im=Image.new('RGBA',(W,200),(0,0,0,0)); d=ImageDraw.Draw(im); c=W//2
        d.ellipse([c-62,20,c+2,84],fill=(235,60,80,255)); d.ellipse([c-2,20,c+62,84],fill=(235,60,80,255)); d.polygon([(c-60,62),(c+60,62),(c,150)],fill=(235,60,80,255)); return crop(im)
    if style=='note':
        f=F(56); card=Image.new('RGBA',(W,1000),(0,0,0,0)); cd=ImageDraw.Draw(card)
        bb=cd.multiline_textbbox((W/2,500),text,font=f,anchor='mm',align='center',spacing=26,language='hi'); box=[bb[0]-70,bb[1]-80,bb[2]+70,bb[3]+70]
        cd.rounded_rectangle([box[0]+12,box[1]+16,box[2]+12,box[3]+16],18,fill=(0,0,0,90)); cd.rounded_rectangle(box,18,fill=(252,244,222,255),outline=(200,170,120,255),width=4)
        for yy in range(int(box[1])+60,int(box[3])-20,70): cd.line([box[0]+30,yy+28,box[2]-30,yy+28],fill=(225,210,180,255),width=2)
        cd.polygon([(box[0]+20,box[1]-18),(box[0]+150,box[1]-18),(box[0]+130,box[1]+22),(box[0],box[1]+22)],fill=(240,220,120,200))
        cd.multiline_text((W/2,500),text,font=f,anchor='mm',align='center',spacing=26,fill=(70,45,35,255),language='hi')
        return crop(card.rotate(-2,resample=Image.BICUBIC))
    if style=='badge':
        f=F(40); im=Image.new('RGBA',(W,120),(0,0,0,0)); d=ImageDraw.Draw(im); bb=d.textbbox((60,60),text,font=f,anchor='lm',language='hi')
        d.rounded_rectangle([bb[0]-24,bb[1]-16,bb[2]+24,bb[3]+16],30,fill=(230,40,60,220)); d.text((60,60),text,font=f,anchor='lm',fill=(255,255,255,255),language='hi'); return crop(im)
    sz={'sub':58,'title':100,'part':54,'end':74,'brand':58,'small':42,'tag':40}[style]
    f=F(sz); im=Image.new('RGBA',(W,800),(0,0,0,0)); d=ImageDraw.Draw(im)
    bb=d.multiline_textbbox((W/2,400),text,font=f,anchor='mm',align='center',spacing=sz*.35,language='hi')
    if style=='sub': d.rounded_rectangle([bb[0]-40,bb[1]-34,bb[2]+40,bb[3]+38],radius=28,fill=(0,0,0,145))
    if style=='title': d.rounded_rectangle([bb[0]-50,bb[1]-40,bb[2]+50,bb[3]+46],radius=40,fill=(230,40,60,235))
    if style=='part': d.rounded_rectangle([bb[0]-36,bb[1]-24,bb[2]+36,bb[3]+28],radius=30,fill=(255,255,255,235))
    if style=='tag': d.rounded_rectangle([bb[0]-30,bb[1]-20,bb[2]+30,bb[3]+24],radius=24,fill=(20,20,20,190))
    col={'part':(200,30,50),'brand':(255,220,150)}.get(style,(255,255,255))
    sw=0 if style in('sub','title','part','tag') else 5
    d.multiline_text((W/2,400),text,font=f,anchor='mm',align='center',spacing=sz*.35,fill=col+(255,),language='hi',stroke_width=sw,stroke_fill=(70,30,30,230))
    return crop(im)
def blend(fr,ov,yc,alpha):
    h=ov.shape[0]; y0=int(yc-h/2); y0=max(0,min(H-h,y0)); roi=fr[y0:y0+h].astype(np.float32)
    a=ov[:,:,3:4].astype(np.float32)/255*alpha; fr[y0:y0+h]=(roi*(1-a)+ov[:,:,:3]*a).astype(np.uint8)
yy,xx=np.mgrid[0:H,0:W]; _r=np.sqrt(((xx-W/2)/(W*.8))**2+((yy-H/2)/(H*.75))**2)
VIG=np.repeat((np.clip(1.1-_r*.45,0.6,1)*255).astype(np.uint8)[...,None],3,2)
# ---------------- scene build
SKY_FX={'clouds','birds','kites','stars','sparkles'}
def build(sc):
    kind=sc.get('bg','village'); time=sc.get('time','day'); seed=sc.get('seed',1)
    im,glows,gy=G.background(kind,time,seed); b=G.bgr(im)
    lights=[(l[0],l[1],l[2] if len(l)>2 else 260,(255,170,80),.7) for l in sc.get('lights',[])]
    if glows: b=cv2.add(b,G.glow(glows))
    fg,f=G.newfg(); G.foreground(f,kind,time,gy)
    dim={'night':0.72,'sunset':0.92}.get(time,1.0) if kind not in G.WALLS else (0.8 if time=='night' else 1.0)
    for p in sc.get('props',[]):
        if not p.get('front') and 'on' not in p: G.prop(f,dict(p,y=p.get('y',gy)),dim)
    infos=[]; sprites=[]
    for ci,c in enumerate(sc.get('chars',[])):
        c=dict(c); y=c.pop('y',gy); x=c.pop('x',540); kd=c.pop('kind','man'); c.pop('name',None)
        hh=c.get('h') or G.KINDS[kd]['h']
        G.ell(f,x,y-4,0.24*hh,0.035*hh,(0,0,0,int(70*dim)))
        L,d=G.newfg()
        inf=G.figure(d,x,y,kd,dim=dim,**{k:v for k,v in c.items() if k in('h','cloth','pose','expr','back','rh','lh','mustache')}); infos.append(inf)
        for p in sc.get('props',[]):
            if p.get('on')==ci:
                hd=p.get('hand'); hx,hy=(inf['rh'] if hd=='r' else inf['lh'] if hd=='l' else ((inf['lh'][0]+inf['rh'][0])/2,(inf['lh'][1]+inf['rh'][1])/2))
                G.prop(d,dict(p,x=hx+p.get('dx',0),y=hy+p.get('dy',0),s=p.get('s',60)*inf['h']/600),dim)
        sprites.append(make_sprite(L,(x+OX,y+OY)))
    fr_,ff=G.newfg()
    for p in sc.get('props',[]):
        if p.get('front') and 'on' not in p: G.prop(ff,dict(p,y=p.get('y',gy)),dim)
    if lights: b=cv2.add(b,G.glow(lights))
    if time=='night' and kind not in G.WALLS and not lights: pass
    pm,inv=G.pack(fg); front=G.pack(fr_) if fr_.getbbox() else None
    if 'rain' in sc.get('fx',[]) and kind not in G.WALLS: b=cv2.convertScaleAbs(b,alpha=0.75)
    return dict(bg=b,pm=pm,inv=inv,front=front,sprites=sprites,infos=infos,dim=dim,time=time,kind=kind,gy=gy)
def make_sprite(layer,anchor):
    bb=layer.getbbox()
    if not bb: return None
    K=G.K; pad=8*K; x0,y0=max(0,bb[0]-pad),max(0,bb[1]-pad); x1,y1=min(layer.width,bb[2]+pad),min(layer.height,bb[3]+pad)
    x0-=x0%K; y0-=y0%K
    cr=layer.crop((x0,y0,x1,y1)); w,h=max(1,(x1-x0)//K),max(1,(y1-y0)//K)
    a=np.array(cr.resize((w,h),Image.LANCZOS)).astype(np.float32)
    rgb,al=a[:,:,2::-1],a[:,:,3:4]/255
    gx=np.linspace(1.06,0.84,w)[None,:,None]; gy_=np.linspace(1.04,0.94,h)[:,None,None]
    rgb=np.clip(rgb*gx*gy_,0,255)
    msk=(al[:,:,0]*255).astype(np.uint8); ol=cv2.dilate(msk,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    ol=cv2.GaussianBlur(ol,(3,3),0).astype(np.float32)[:,:,None]/255
    oc=np.array([28,22,34],np.float32)
    out_a=np.maximum(al,ol*0.92); rgb=(rgb*al+oc*(out_a-al))/np.maximum(out_a,1e-3)
    pm=(rgb*out_a).astype(np.uint8); A=(out_a*255).astype(np.uint8)
    return dict(pm=np.ascontiguousarray(pm),a=np.ascontiguousarray(np.repeat(A,3,2)),ox=x0/K,oy=y0/K,anchor=anchor)
def char_motion(i,t,speak):
    ph=i*1.7
    th=math.radians(0.7*math.sin(0.8*t+ph)+(1.6*math.sin(5.5*t)*speak if speak else 0))
    sy=1+0.009*math.sin(2.1*t+ph)+(0.006*speak*math.sin(9*t) if speak else 0)
    return th,sy
def char_matrix(sp,th,sy):
    ax,ay=sp['anchor']; c,s=math.cos(th),math.sin(th)
    M=np.array([[c,-s*sy,0],[s,c*sy,0]],np.float64)
    M[:,2]=np.array([ax,ay])-M[:,:2]@np.array([ax,ay])
    return M
def compose(A,M):
    A=A.astype(np.float64); R=np.zeros((2,3)); R[:,:2]=A[:,:2]@M[:,:2]; R[:,2]=A[:,:2]@M[:,2]+A[:,2]; return R
def paste_sprite(fr,sp,Mfull):
    S=Mfull.copy(); S[:,2]=Mfull[:,:2]@np.array([sp['ox'],sp['oy']])+Mfull[:,2]
    h,w=sp['a'].shape[:2]; cs=np.array([[0,0,1],[w,0,1],[0,h,1],[w,h,1]],np.float64)@S.T
    X0,Y0=max(0,int(cs[:,0].min())-2),max(0,int(cs[:,1].min())-2); X1,Y1=min(W,int(cs[:,0].max())+3),min(H,int(cs[:,1].max())+3)
    if X1<=X0 or Y1<=Y0: return
    S2=S.copy(); S2[:,2]-=[X0,Y0]; S2=S2.astype(np.float32); sz=(X1-X0,Y1-Y0)
    pm=cv2.warpAffine(sp['pm'],S2,sz,flags=cv2.INTER_LINEAR); a=cv2.warpAffine(sp['a'],S2,sz,flags=cv2.INTER_LINEAR)
    roi=fr[Y0:Y1,X0:X1]; fr[Y0:Y1,X0:X1]=cv2.add(cv2.multiply(roi,cv2.bitwise_not(a),scale=1/255),pm)

def camA(z,cx,cy,rot=0):
    hw,hh=W/(2*z),H/(2*z); cx=min(max(cx,hw-OX+2),W+OX-hw-2); cy=min(max(cy,hh-OY+2),H+OY-hh-2)
    c,s=math.cos(rot)*z,math.sin(rot)*z; bx,by=cx+OX,cy+OY
    return np.float32([[c,-s,W/2-(c*bx-s*by)],[s,c,H/2-(s*bx+c*by)]])
def cam(sc,t,dur):
    m=sc.get('cam','in'); fx,fy=sc.get('focus',[540,1250]); u=t/dur; e=u*u*(3-2*u)
    if m=='in': return camA(1.03+0.09*e,fx,fy)
    if m=='out': return camA(1.12-0.09*e,fx,fy)
    if m=='left': return camA(1.08,fx+40-80*e,fy)
    if m=='right': return camA(1.08,fx-40+80*e,fy)
    if m=='shake': return camA(1.06,fx+6*math.sin(t*37),fy+5*math.sin(t*29))
    if m=='sway': return camA(1.05,fx,fy,0.02*math.sin(t*1.2))
    return camA(1.04,fx,fy)
def faces(fr,A0,t,B,speaking,Ms=None):
    for i,inf in enumerate(B['infos']):
        A=Ms[i] if Ms and i<len(Ms) and Ms[i] is not None else A0; z=math.hypot(A[0,0],A[1,0])
        if inf.get('back') or 'eyes' not in inf: continue
        hr=inf['hr']; fc=tuple(int(v*inf['dim']) for v in G.FACE[::-1])
        if ((t+i*1.37)%3.9)<0.13:
            for ex,ey in inf['eyes']:
                p=G.T(A,ex,ey); cv2.ellipse(fr,G.ip(p),(int(0.21*hr*z*8),int(0.23*hr*z*8)),0,0,360,fc,-1,cv2.LINE_AA,3)
                cv2.line(fr,G.ip((p[0]-0.12*hr*z,p[1])),G.ip((p[0]+0.12*hr*z,p[1])),(20,20,30),max(1,int(0.06*hr*z)),cv2.LINE_AA,3)
        a=speaking.get(i)
        if a is not None:
            p=G.T(A,*inf['mouth']); cv2.ellipse(fr,G.ip(p),(int(0.3*hr*z*8),int(0.17*hr*z*8)),0,0,360,fc,-1,cv2.LINE_AA,3)
            cv2.ellipse(fr,G.ip(p),(int((0.13+0.06*a)*hr*z*8),int((0.03+0.15*a)*hr*z*8)),0,0,360,(40,30,110),-1,cv2.LINE_AA,3)
        if B.get('cry',{}).get(i):
            for k,(ex,ey) in enumerate(inf['eyes']):
                ph=((t*0.9+k*0.4)%1.0); p=G.T(A,ex+(0.05 if k else -0.05)*hr,ey+0.15*hr+ph*0.9*hr)
                cv2.ellipse(fr,G.ip(p),(int(0.05*hr*z*8),int(0.08*hr*z*8)),0,0,360,(250,210,150),-1,cv2.LINE_AA,3)
def render_scene(args):
    i,sc,plan,out=args
    if sc.get('image') and os.path.exists(sc['image']): return render_ai_scene(args)
    B=build(sc); B['cry']={j:1 for j,c in enumerate(sc.get('chars',[])) if c.get('expr') in('cry','joy')}
    dur=plan['dur']; fx=sc.get('fx',[]); fr_fx0=[f for f in fx if f in SKY_FX]; fr_fx1=[f for f in fx if f not in SKY_FX]
    ovs=[(a,b,txt(tx,st),y,st) for a,b,tx,st,y in plan['texts']]
    tmp=out+'.tmp.mp4'
    pr=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','20','-preset','veryfast','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
    for k in range(int(round(dur*FPS))):
        t=k/FPS; A=cam(sc,t,dur)
        fr=cv2.warpAffine(B['bg'],A,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        for f in fr_fx0: (G.FX[f](fr,A,t,B['time']) if f=='clouds' else G.FX[f](fr,A,t))
        fr=cv2.add(cv2.multiply(fr,cv2.warpAffine(B['inv'],A,(W,H),borderValue=(255,255,255)),scale=1/255),cv2.warpAffine(B['pm'],A,(W,H)))
        speaking={}
        for (a,b,who,env) in plan['lips']:
            if a<=t<b: j=int((t-a)*FPS); speaking[who]=env[min(j,len(env)-1)]
        Ms=[]
        for ci,sp in enumerate(B['sprites']):
            if sp is None: Ms.append(None); continue
            th,sy=char_motion(ci,t,speaking.get(ci,0)); Mf=compose(A,char_matrix(sp,th,sy)); Ms.append(Mf); paste_sprite(fr,sp,Mf)
        if B['front'] is not None:
            fpm,finv=B['front']; fr=cv2.add(cv2.multiply(fr,cv2.warpAffine(finv,A,(W,H),borderValue=(255,255,255)),scale=1/255),cv2.warpAffine(fpm,A,(W,H)))
        faces(fr,A,t,B,speaking,Ms)

        for f in fr_fx1:
            if f=='rain' and B['kind'] in G.WALLS:
                wr=G.WINDOWS.get(B['kind'])
                if wr:
                    p0=G.T(A,wr[0],wr[1]); p1=G.T(A,wr[2],wr[3]); x0,y0,x1,y1=int(p0[0]),int(p0[1]),int(p1[0]),int(p1[1])
                    rt=fr.copy(); G.fx_rain(rt,A,t); fr[y0:y1,x0:x1]=rt[y0:y1,x0:x1]
            else: G.FX[f](fr,A,t)
        fr=cv2.multiply(fr,VIG,scale=1/255)
        for a,b,ov,y,st in ovs:
            if a<=t<b:
                al=(min(1,(t-a)/0.3,(b-t)/0.3) if b<dur-0.01 else min(1,(t-a)/0.3)) if not (plan.get('first') and st in('title','part','tag')) else (min(1,(b-t)/0.3) if b<dur-0.01 else 1)
                if st=='note':
                    s_=0.85+0.15*min(1,(t-a)/0.35); o2=cv2.resize(ov,None,fx=s_,fy=s_) if s_<1 else ov
                    if o2.shape[1]<W: pad=W-o2.shape[1]; o2=cv2.copyMakeBorder(o2,0,0,pad//2,pad-pad//2,cv2.BORDER_CONSTANT,value=0)
                    blend(fr,o2[:, :W],y,al)
                else: blend(fr,ov,y,al)
        fa=min(1,(t+1/FPS)/0.25 if not plan.get('first') else 1,(dur-t)/0.25)
        if fa<1: fr=cv2.convertScaleAbs(fr,alpha=fa)
        pr.stdin.write(fr.tobytes())
    pr.stdin.close(); assert pr.wait()==0; os.replace(tmp,out); return out
def render_ai_scene(args):
    import ai as AI
    i,sc,plan,out=args; B=AI.build(sc); dur=plan['dur']
    fx=[f for f in sc.get('fx',[]) if f in('rain','fireflies','motes','confetti','leaves','birds')]
    ovs=[(a,b,txt(tx,st),y,st) for a,b,tx,st,y in plan['texts']]
    tmp=out+'.tmp.mp4'; I=np.float32([[1,0,-OX],[0,1,-OY]])
    pr=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','19','-preset','veryfast','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
    for k in range(int(round(dur*FPS))):
        t=k/FPS; fr=AI.frame(B,sc,t,dur)
        for f in fx: G.FX[f](fr,I,t)
        fr=cv2.multiply(fr,VIG,scale=1/255)
        for a,b,ov,y,st in ovs:
            if a<=t<b:
                al=(min(1,(t-a)/0.3,(b-t)/0.3) if b<dur-0.01 else min(1,(t-a)/0.3)) if not (plan.get('first') and st in('title','part','tag')) else (min(1,(b-t)/0.3) if b<dur-0.01 else 1)
                if st=='note':
                    s_=0.85+0.15*min(1,(t-a)/0.35); o2=cv2.resize(ov,None,fx=s_,fy=s_) if s_<1 else ov
                    if o2.shape[1]<W: pad=W-o2.shape[1]; o2=cv2.copyMakeBorder(o2,0,0,pad//2,pad-pad//2,cv2.BORDER_CONSTANT,value=0)
                    blend(fr,o2[:, :W],y,al)
                else: blend(fr,ov,y,al)
        fa=min(1,(t+1/FPS)/0.25 if not plan.get('first') else 1,(dur-t)/0.25)
        if fa<1: fr=cv2.convertScaleAbs(fr,alpha=fa)
        pr.stdin.write(fr.tobytes())
    pr.stdin.close(); assert pr.wait()==0; os.replace(tmp,out); return out
# ---------------- audio
def music(n,regions):
    m=np.zeros(n); t=np.arange(n)/SR
    def note(f,at,L,g,dec=3.0):
        i=int(at*SR); L=min(int(L*SR),n-i)
        if L<=0 or i<0: return
        tt=np.arange(L)/SR; m[i:i+L]+=(np.sin(2*np.pi*f*tt)+0.35*np.sin(2*np.pi*2*f*tt)+0.12*np.sin(2*np.pi*3*f*tt))*np.exp(-tt*dec)*np.minimum(tt/0.005,1)*g
    MAJ=[[261.6,329.6,392.0],[196.0,246.9,293.7],[220.0,261.6,329.6],[174.6,220.0,261.6]]; MIN=[[220.0,261.6,329.6],[174.6,220.0,261.6],[261.6,329.6,392.0],[196.0,246.9,293.7]]
    for (s,e,mood) in regions:
        prog=MIN if mood in('sad','tense') else MAJ; beat={'happy':0.5,'hopeful':0.6,'sad':0.8,'tense':0.7,'emotional':0.7}.get(mood,0.6); x=s; b=0
        if mood=='tense':
            i0,i1=int(s*SR),int(e*SR); tt=t[i0:i1]; m[i0:i1]+=(np.sin(2*np.pi*55*tt)+.5*np.sin(2*np.pi*82.4*tt))*0.09*(0.6+0.4*np.sin(2*np.pi*0.2*tt))
        while x<e-0.2:
            c=prog[(b//8)%4]; f=c[[0,1,2,1,0,2,1,2][b%8]]*2
            if mood in('happy','hopeful'): note(f,x,1.2,0.06,4)
            elif mood in('sad','emotional') and b%2==0: note(f,x,1.8,0.05,2.2)
            elif mood=='tense' and b%4==0: note(c[0],x,0.6,0.06,6)
            if b%8==0: [note(cc,x,beat*8,0.03 if mood=='happy' else 0.045,0.5) for cc in c]
            x+=beat; b+=1
    return m
def sfx(n,events,rng=np.random.default_rng(3)):
    o=np.zeros(n); e_n={}
    def add(at,w):
        i=int(at*SR); L=min(len(w),n-i)
        if L>0 and i>=0: o[i:i+L]+=w[:L]
    for typ,at in events:
        tt=np.arange(int(SR*2.5))/SR
        if typ=='knock':
            for k in range(3): x=tt[:int(.35*SR)]; add(at+k*0.45,(np.sin(2*np.pi*95*x)*np.exp(-x*28)+.5*rng.standard_normal(len(x))*np.exp(-x*90))*0.6)
        elif typ=='snap': x=tt[:int(.25*SR)]; add(at,np.sin(2*np.pi*900*x*(1-x))*np.exp(-x*25)*0.45)
        elif typ=='whoosh': x=tt[:int(1.4*SR)]; add(at,np.convolve(rng.standard_normal(len(x)),np.ones(40)/40,'same')*np.sin(np.pi*x/1.4)*0.6)
        elif typ=='bell':
            x=tt[:int(2*SR)]; add(at,sum(np.sin(2*np.pi*f*x)*a for f,a in((880,1),(1320,.5),(2200,.25)))*np.exp(-x*2.2)*0.25*(np.sin(2*np.pi*12*x)>-0.2))
        elif typ=='thunder': x=tt; add(at,np.convolve(rng.standard_normal(len(x)),np.ones(300)/300,'same')*np.exp(-x*1.3)*np.minimum(x/0.1,1)*6)
        elif typ=='cheer': x=tt; add(at,np.convolve(rng.standard_normal(len(x)),np.ones(8)/8,'same')*np.sin(np.pi*x/2.5)*0.35*(1+0.3*np.sin(2*np.pi*7*x)))
        elif typ=='horn': x=tt[:int(1.5*SR)]; add(at,(np.sign(np.sin(2*np.pi*220*x))*.5+np.sin(2*np.pi*277*x))*np.minimum(x/0.05,1)*np.minimum((1.5-x)/0.2,1)*0.18)
        elif typ=='heartbeat':
            for k in range(4): x=tt[:int(.2*SR)]; add(at+k*0.8,np.sin(2*np.pi*55*x)*np.exp(-x*20)*0.9); add(at+k*0.8+0.22,np.sin(2*np.pi*50*x)*np.exp(-x*22)*0.6)
        elif typ=='hammer':
            for k in range(int(e_n.get(at,6))): x=tt[:int(.3*SR)]; add(at+k*0.75,(np.sin(2*np.pi*1800*x)*.5+np.sin(2*np.pi*2650*x)*.3+rng.standard_normal(len(x))*.4)*np.exp(-x*30)*0.5)
        elif typ=='door': x=tt[:int(.6*SR)]; add(at,np.sin(2*np.pi*(300-200*x)*x)*np.exp(-x*6)*0.3)
        elif typ=='phone':
            for k in range(3): x=tt[:int(.8*SR)]; add(at+k*1.2,(np.sin(2*np.pi*1000*x)+np.sin(2*np.pi*1300*x))*0.12*(np.sin(2*np.pi*20*x)>0))
    return o
def rain_noise(n,ranges,rng=np.random.default_rng(5)):
    o=np.zeros(n)
    for s,e in ranges:
        i0,i1=int(s*SR),int(e*SR); x=rng.standard_normal(i1-i0); o[i0:i1]+=np.convolve(x,np.ones(3)/3,'same')*0.06
    return o
# ---------------- cover image (1080x1920 JPEG) for Facebook / Instagram / YouTube
def make_cover(video,out,title,part,parts,true_story=False,cover_t=3.0,image=None):
    if image and os.path.exists(image):
        im=Image.open(image).convert('RGB').resize((W,H),Image.LANCZOS)
    else:
        tmp=out+'.frame.png'
        subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',str(cover_t),'-i',video,'-frames:v','1',tmp],check=False)
        if not os.path.exists(tmp): return
        im=Image.open(tmp).convert('RGB'); os.remove(tmp)
        # hide the small in-video text: blur the top band, then darken it with a gradient
        from PIL import ImageFilter
        top=im.crop((0,0,W,900)).filter(ImageFilter.GaussianBlur(14)); im.paste(top,(0,0))
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    for y in range(0,1000): d.line([(0,y),(W,y)],fill=(10,6,20,int(215*(1-y/1000)**1.3)))
    for y in range(1500,H): d.line([(0,y),(W,y)],fill=(10,6,20,int(200*((y-1500)/420)**1.5)))
    im=Image.alpha_composite(im.convert('RGBA'),ov); d=ImageDraw.Draw(im)
    # title: as big as fits, up to 2 lines
    words=title.split(); lines=[title]
    for sz in (190,170,150,132,116,100):
        f=F(sz); lines=[title]
        if d.textlength(title,font=f,language='hi')>W-120 and len(words)>1:
            best=None
            for k in range(1,len(words)):
                a_,b_=' '.join(words[:k]),' '.join(words[k:]); w_=max(d.textlength(a_,font=f,language='hi'),d.textlength(b_,font=f,language='hi'))
                if best is None or w_<best[0]: best=(w_,[a_,b_])
            lines=best[1]
        if max(d.textlength(l,font=f,language='hi') for l in lines)<=W-120: break
    txt_='\n'.join(lines); y0=(300 if len(lines)==1 else 250) if not image else 70
    d.multiline_text((W/2,y0+8),txt_,font=f,anchor='ma',align='center',spacing=sz*0.25,fill=(0,0,0,160),language='hi')
    d.multiline_text((W/2,y0),txt_,font=f,anchor='ma',align='center',spacing=sz*0.25,fill=(255,214,70,255),language='hi',stroke_width=8,stroke_fill=(70,20,10,255))
    bb=d.multiline_textbbox((W/2,y0),txt_,font=f,anchor='ma',align='center',spacing=sz*0.25,language='hi',stroke_width=8)
    pf=F(64); ptxt=f'भाग {part}/{parts}'; pw=d.textlength(ptxt,font=pf,language='hi')
    py=bb[3]+(60 if not image else 22); d.rounded_rectangle([W/2-pw/2-44,py-12,W/2+pw/2+44,py+92],46,fill=(230,40,60,255)); d.text((W/2,py+40),ptxt,font=pf,anchor='mm',fill=(255,255,255,255),language='hi')
    if true_story:
        tf=F(44); tt='सच्ची घटना पर आधारित'; tw=d.textlength(tt,font=tf,language='hi')
        d.rounded_rectangle([W/2-tw/2-30,py+120,W/2+tw/2+30,py+196],38,fill=(255,255,255,235)); d.text((W/2,py+158),tt,font=tf,anchor='mm',fill=(30,30,30,255),language='hi')
    bf=F(60); d.text((W/2,H-150),'Rozana Ek Kahani',font=bf,anchor='mm',fill=(255,225,160,255),stroke_width=4,stroke_fill=(60,20,20,255))
    im.convert('RGB').save(out,quality=92)
# ---------------- main
# next-part times shown on end cards (keep in sync with the posting schedule: 09:17 13:17 18:17 21:17 IST)
NEXT_SHOW={2:'आज दोपहर 1 बजे',3:'आज शाम 6 बजे',4:'आज रात 9 बजे'}
NEXT_SPOKEN={2:'आज दोपहर एक बजे',3:'आज शाम छह बजे',4:'आज रात नौ बजे'}
NUMW={2:'दो',3:'तीन',4:'चार'}
def main(path,outdir):
    S=json.load(open(path)); os.makedirs(outdir,exist_ok=True)
    from kokoro_onnx import Kokoro
    kk=Kokoro(os.path.join(HERE,'models','kokoro-v1.0.onnx'),os.path.join(HERE,'models','voices-v1.0.bin'))
    part,parts=S.get('part',1),S.get('parts',4); title=S['title']; scenes=list(S['scenes'])
    last=part>=parts
    endsc=dict(bg='bokeh',cam='still',fx=['motes'],lines=[dict(voice='narrator',text=((S.get('moral_spoken') or S.get('moral',''))+' ऐसी और कहानियों के लिए, रोज़ाना एक कहानी को फ़ॉलो कीजिए।') if last else 'आगे क्या होगा? जानने के लिए, रोज़ाना एक कहानी को फ़ॉलो कीजिए।',
            show=S.get('moral','') if last else 'आगे क्या होगा…?',style='end',y=720,pre=0.4)],end=True,mood=S.get('end_mood','hopeful'))
    scenes.append(endsc)
    voice=[]; plans=[]; ta=0; regions=[]; events=[]; rains=[]
    for si,sc in enumerate(scenes):
        t=0; texts=[]; lips=[]
        for li,L in enumerate(sc.get('lines',[])):
            who=L.get('who'); vk=L.get('voice') or (sc['chars'][who]['kind'] if who is not None else 'narrator')
            v,sp=VOICES.get(vk,VOICES['narrator']); pre=L.get('pre',0.15 if (si==0 and li==0) else 0.3); t+=pre
            a,_=kk.create(L['text'],voice=v,speed=L.get('speed',sp),lang='hi'); d=len(a)/24000
            voice.append((ta+t,a)); st=L.get('style','sub'); y=L.get('y',(1250 if sc.get('image') else 720) if st=='note' else (1560 if sc.get('image') else 330))
            if L.get('show',L['text']): texts.append([max(0,t-0.15),t+d+0.4,L.get('show',L['text']),st,y])
            if who is not None:
                hop=24000//FPS; env=np.array([np.abs(a[j:j+hop]).mean() for j in range(0,len(a),hop)]); env=np.clip(env/(env.max()+1e-6)*1.4,0,1); env[env<0.12]=0
                lips.append((t,t+d,who,env))
            t+=d
        t+=sc.get('tail',0.7)
        if sc.get('end'):
            texts+=[[1.0,0,'HEART','heart',930]] if last else []
            texts+=[[1.0,0,'Rozana Ek Kahani','brand',1060],[1.3,0,'Facebook और Instagram पर Follow करें','small',1140]]
            if S.get('ask'): texts+=[[1.8,0,S['ask'],'part',1290],[2.1,0,'कमेंट में बताइए','small',1390]]
            t+=1.6
        dur=round(max(t,sc.get('min',0))*FPS)/FPS
        for x in texts:
            if x[3] in('end','brand','small','heart') or (sc.get('end') and x[3]=='part'): x[1]=dur
        for k in range(len(texts)-1):
            if texts[k][3]==texts[k+1][3]=='sub': texts[k][1]=min(texts[k][1],texts[k+1][0]-0.05)
        if texts and texts[-1][3]!='sub': texts[-1][1]=dur
        elif texts: texts[-1][1]=min(dur,max(texts[-1][1],dur-0.3))
        if si==0:
            te=min([dur,4.2]+[x[0]-0.05 for x in texts if x[3]=='note'])
            ty=330 if sc.get('image') else 560
            hook=S.get('hook')
            if hook: texts+=[[0.0,te,hook,'title',ty],[0.0,te,f'{title} · भाग {part}/{parts}','part',ty+130]]
            else: texts+=[[0.0,te,title,'title',ty],[0.0,te,f'भाग {part} / {parts}','part',ty+130]]
            if S.get('true_story'): texts.append([0.0,te,'सच्ची घटना पर आधारित','tag',ty+220])
        if not sc.get('end'): texts.append([0,dur,f'भाग {part}/{parts}','badge',170])
        regions.append((ta,ta+dur,sc.get('mood',S.get('mood','hopeful'))))
        events+=[(e['type'],ta+e.get('at',0)) for e in sc.get('sfx',[])]
        if 'rain' in sc.get('fx',[]): rains.append((ta,ta+dur))
        plans.append(dict(dur=dur,texts=[tuple(x) for x in texts],lips=lips,first=(si==0))); ta+=dur
    T=ta; n=int(SR*T)
    slug=S.get('file',title).replace('/',' ')
    outs=[os.path.join(outdir,f'.sc{i}.mp4') for i in range(len(scenes))]
    jobs=sorted([(i,scenes[i],plans[i],outs[i]) for i in range(len(scenes))],key=lambda j:-j[2]['dur'])
    with Pool(2) as pool: pool.map(render_scene,jobs,chunksize=1)
    # audio
    m=music(n,regions); m/=np.abs(m).max()+1e-9
    v=np.zeros(n)
    for s,a in voice:
        a=np.interp(np.arange(int(len(a)*SR/24000))*24000/SR,np.arange(len(a)),a); j=int(s*SR); v[j:j+len(a)]+=a[:max(0,n-j)]
    v/=np.abs(v).max()+1e-9; t=np.arange(n)/SR
    env=np.convolve((np.abs(v)>0.02).astype(float),np.ones(int(.4*SR))/(.4*SR),'same')
    out=0.9*v+0.33*m*(1-0.55*np.clip(env*3,0,1))+sfx(n,events)+rain_noise(n,rains); out*=np.clip((T-t)/1.5,0,1)*np.clip(t/0.3,0,1)
    d=(np.clip(out/np.abs(out).max()*0.9,-1,1)*32767).astype(np.int16)
    wav=os.path.join(outdir,'.mix.wav'); w=wave.open(wav,'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()
    lst=os.path.join(outdir,'.list.txt'); open(lst,'w').write(''.join(f"file '{os.path.abspath(o)}'\n" for o in outs))
    vid=os.path.join(outdir,'.v.mp4'); final=os.path.join(outdir,f'{slug} Part {part}.mp4')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',lst,'-c','copy',vid],check=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',vid,'-i',wav,'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',final],check=True)
    for o in outs+[wav,lst,vid]:
        try: os.remove(o)
        except OSError: pass
    make_cover(outs[0] if False else final,final[:-4]+'.cover.jpg',title,part,parts,S.get('true_story'),cover_t=min(plans[0]['dur']-0.4,max(4.8,plans[0]['dur']*0.75)),image=next((s_.get('image') for s_ in scenes if s_.get('image')),None))
    json.dump({'duration':round(T,3),'end_card_start':round(T-plans[-1]['dur'],3),'title':title,'part':part},open(final+'.json','w'),ensure_ascii=False)
    print(final,round(T,1)); return final
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
