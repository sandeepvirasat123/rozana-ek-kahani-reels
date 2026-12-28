"""Generate a 3D-animation-style picture for every scene of a part with Cloudflare Workers AI (free daily allowance).
python3 tools/ai_images.py stories/DATE/partN.json CACHE_DIR  -> writes partN.ai.json with "image" paths.
Story: "cast": {"KEY": "look description"}; scene: "ai": "English description using {KEY}".
Env: CF_ACCOUNT_ID, CF_API_TOKEN, CF_MODEL (default @cf/black-forest-labs/flux-2-klein-4b)."""
import sys,os,json,time,base64,hashlib,re,requests
ACC=os.environ.get('CF_ACCOUNT_ID'); TOK=os.environ.get('CF_API_TOKEN')
MODEL=os.environ.get('CF_MODEL') or '@cf/black-forest-labs/flux-2-klein-4b'
STYLE=('Cinematic 3D animated film still, high-end Pixar-quality render of an emotional Indian family drama. Natural, relatable Indian '
       'people with realistic proportions and expressive faces showing clear emotion, ordinary everyday clothes, authentic everyday Indian '
       'details (steel utensils, charpai, gas stove, school bags, scooters, small shops, mobile phones, calendars on the wall). Dramatic '
       'cinematic lighting that matches the mood, film colour grading, shallow depth of field, vertical 9:16 frame, the main faces large '
       'in the middle of the frame, everyone fully clothed and family friendly, show only the characters described and no extra people, no text, no letters or writing on signs, no watermark')
W_,H_=864,1536
def run(prompt,seed,refs=()):
    url=f'https://api.cloudflare.com/client/v4/accounts/{ACC}/ai/run/{MODEL}'
    form={'prompt':(None,prompt),'width':(None,str(W_)),'height':(None,str(H_)),'seed':(None,str(seed))}
    for k,r in enumerate(refs[:4]): form[f'input_image_{k}']=(f'ref{k}.jpg',open(r,'rb'),'image/jpeg')
    resp=requests.post(url,headers={'Authorization':f'Bearer {TOK}'},files=form,timeout=240)
    ct=resp.headers.get('content-type','')
    if resp.status_code>=400: raise RuntimeError(f'{resp.status_code} {resp.text[:300]}')
    if ct.startswith('image/'): return resp.content
    j=resp.json(); img=(j.get('result') or {}).get('image')
    if not img: raise RuntimeError(f'no image in response: {str(j)[:300]}')
    return base64.b64decode(img)
def gen(prompt,seed,out,refs=(),tries=3):
    for k in range(tries):
        try:
            data=run(prompt,seed,refs)
            if len(data)>10000: open(out,'wb').write(data); return True
        except Exception as e: print('image attempt',k+1,'failed:',e)
        time.sleep(8*(k+1))
    return False
def main(path,cache):
    if not (ACC and TOK): sys.exit('CF_ACCOUNT_ID / CF_API_TOKEN secrets missing')
    P=json.load(open(path)); os.makedirs(cache,exist_ok=True)
    cast=P.get('cast',{}); seed0=int(hashlib.md5(P.get('title','x').encode()).hexdigest()[:6],16)%100000
    # 1) one reference picture per character (same seed every day for the same story = same faces in all 4 parts)
    refs={}
    for i,(key,look) in enumerate(cast.items()):
        out=os.path.join(cache,f'cast_{key}.jpg')
        if os.path.exists(out) or gen(f'{STYLE}. Full-body character reference of {look}, standing and facing the camera, friendly smile, plain light background',seed0+100+i,out):
            refs[key]=out; print('cast',key,'ok')
    # 2) scenes, with the reference pictures of the characters that appear in them
    ok=0
    for i,sc in enumerate(P['scenes']):
        desc=sc.get('ai')
        if not desc: continue
        keys=[k for k in re.findall(r'\{(\w+)\}',desc) if k in cast]
        ref_list=[refs[k] for k in keys if k in refs]
        intro=''
        if ref_list: intro='Keep each character exactly as in the reference images ('+', '.join(f'image {n}: {cast[k].split(",")[0]}' for n,k in enumerate(k for k in keys if k in refs))+'). '
        for k,look in cast.items(): desc=desc.replace('{'+k+'}',look)
        out=os.path.join(cache,f'p{P.get("part",1)}s{i}.jpg')
        if os.path.exists(out) or gen(f'{STYLE}. {intro}Scene: {desc}',seed0+P.get('part',1)*10+i,out,ref_list):
            sc['image']=out; ok+=1; print('scene',i,'image ok')
        else: print('scene',i,'falls back to the drawn style')
    o=path[:-5]+'.ai.json'; json.dump(P,open(o,'w'),ensure_ascii=False,indent=1); print(o,ok,'images')
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
