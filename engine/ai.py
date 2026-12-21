"""AI-image scenes: depth-based '3D photo' camera moves over a generated still.
A scene with "image": "path.jpg" is rendered with this instead of the drawn cartoon engine."""
import os,math,numpy as np,cv2
W,H=1080,1920
HERE=os.path.dirname(os.path.abspath(__file__))
DEPTH_URL='https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx'
_sess=None
def depth_model():
    global _sess
    if _sess is None:
        import onnxruntime as ort
        p=os.path.join(HERE,'models','depth_anything_v2_small.onnx')
        _sess=ort.InferenceSession(p,providers=['CPUExecutionProvider'])
    return _sess
def depth_of(img):
    """relative depth 0 (far) .. 1 (near), smoothed, at output size"""
    s=depth_model(); h,w=924,518
    x=cv2.resize(img,(w,h),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255
    x=(x-np.array([0.485,0.456,0.406],np.float32))/np.array([0.229,0.224,0.225],np.float32)
    x=np.ascontiguousarray(x.transpose(2,0,1)[None])
    try: d=s.run(None,{s.get_inputs()[0].name:x})[0][0]
    except Exception:
        x2=cv2.resize(img,(518,518))[:,:,::-1].astype(np.float32)/255
        x2=(x2-np.array([0.485,0.456,0.406],np.float32))/np.array([0.229,0.224,0.225],np.float32)
        d=s.run(None,{s.get_inputs()[0].name:np.ascontiguousarray(x2.transpose(2,0,1)[None])})[0][0]
    d=d.astype(np.float32); lo,hi=np.percentile(d,2),np.percentile(d,98); d=np.clip((d-lo)/max(hi-lo,1e-6),0,1)
    d=cv2.resize(d,(W,H),interpolation=cv2.INTER_CUBIC)
    d=cv2.GaussianBlur(d,(0,0),9)          # soft edges -> no tearing
    return d
def build(sc):
    img=cv2.imread(sc['image'])
    img=cv2.resize(img,(W,H),interpolation=cv2.INTER_LANCZOS4) if img.shape[:2]!=(H,W) else img
    # gentle film grade: a little contrast + warmth
    lut=np.clip((np.arange(256)-128)*1.06+128+3,0,255).astype(np.uint8); img=cv2.LUT(img,lut)
    d=depth_of(img)
    Y,X=np.mgrid[0:H,0:W].astype(np.float32)
    return dict(img=img,d=d,X=X,Y=Y)
def frame(B,sc,t,dur):
    m=sc.get('cam','in'); u=t/max(dur,1e-3); e=u*u*(3-2*u)
    fx,fy=sc.get('focus',[540,1150]); fy=min(max(fy,700),1300)
    Z,a,sx,sy=1.08,0.0,0.0,0.0
    if m in('in','shake'): Z=1.06+0.06*e; a=0.05*e
    elif m=='out': Z=1.12-0.06*e; a=0.05*(1-e)
    elif m=='left': Z=1.10; sx=-28+56*e
    elif m=='right': Z=1.10; sx=28-56*e
    elif m=='sway': Z=1.09; sx=14*math.sin(t*0.9); sy=6*math.sin(t*0.7)
    else: Z=1.07+0.02*e; sx=8*math.sin(t*0.6)
    if m=='shake': sx+=4*math.sin(t*31); sy+=3*math.sin(t*27)
    d=B['d']; zf=Z*(1+a*d)
    fxc=min(max(fx,W/2/Z+abs(sx)+2),W-W/2/Z-abs(sx)-2); fyc=min(max(fy,H/2/Z+abs(sy)+2),H-H/2/Z-abs(sy)-2)
    mx=fxc+(B['X']-W/2)/zf+sx*(d-0.35)
    my=fyc+(B['Y']-H/2)/zf+sy*(d-0.35)
    return cv2.remap(B['img'],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
