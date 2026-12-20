"""python3 preview.py part.json out.jpg  -> contact sheet of every scene (no voice), for checking layouts"""
import sys,json,cv2,numpy as np,make as Mk,gfx as G
S=json.load(open(sys.argv[1])); ims=[]
for sc in S['scenes']:
    B=Mk.build(sc); B['cry']={}; dur=6.0; A=Mk.cam(sc,3,dur)
    fr=cv2.warpAffine(B['bg'],A,(G.W,G.H),borderMode=cv2.BORDER_REPLICATE)
    for f in sc.get('fx',[]):
        if f in Mk.SKY_FX: (G.FX[f](fr,A,3,B['time']) if f=='clouds' else G.FX[f](fr,A,3))
    fr=cv2.add(cv2.multiply(fr,cv2.warpAffine(B['inv'],A,(G.W,G.H),borderValue=(255,255,255)),scale=1/255),cv2.warpAffine(B['pm'],A,(G.W,G.H)))
    Ms=[]
    for ci,sp in enumerate(B['sprites']):
        if sp is None: Ms.append(None); continue
        Mf=Mk.compose(A,Mk.char_matrix(sp,0,1)); Ms.append(Mf); Mk.paste_sprite(fr,sp,Mf)
    if B['front'] is not None:
        fpm,finv=B['front']; fr=cv2.add(cv2.multiply(fr,cv2.warpAffine(finv,A,(G.W,G.H),borderValue=(255,255,255)),scale=1/255),cv2.warpAffine(fpm,A,(G.W,G.H)))
    for f in sc.get('fx',[]):
        if f not in Mk.SKY_FX: G.FX[f](fr,A,3)
    fr=cv2.multiply(fr,Mk.VIG,scale=1/255)
    L=sc.get('lines',[])
    if L and L[0].get('show',L[0]['text']): st=L[0].get('style','sub'); Mk.blend(fr,Mk.txt(L[0].get('show',L[0]['text']),st),L[0].get('y',720 if st=='note' else 330),1)
    ims.append(cv2.resize(fr,(270,480)))
while len(ims)%5: ims.append(np.zeros_like(ims[0]))
rows=[np.hstack(ims[i:i+5]) for i in range(0,len(ims),5)]; cv2.imwrite(sys.argv[2],np.vstack(rows))
