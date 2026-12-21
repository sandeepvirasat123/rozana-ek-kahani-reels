"""Generate a 3D-animation-style picture for every scene of a part (free Pollinations image API).
python3 tools/ai_images.py stories/DATE/partN.json CACHE_DIR  -> writes partN.ai.json with "image" paths.
Scenes need "ai": English description; story needs "cast": {"name": "look description"} (optional)."""
import sys,os,json,time,urllib.parse,urllib.request,hashlib
STYLE=('3D animated movie still in Pixar Disney style, cute expressive characters with big eyes, soft cinematic lighting, '
       'highly detailed, vibrant colors, depth of field, vertical 9:16 composition, characters in the lower half of the frame, '
       'empty sky or soft background in the top third, no text, no letters, no watermark')
def gen(prompt,seed,out,tries=4):
    url='https://image.pollinations.ai/prompt/'+urllib.parse.quote(prompt)+f'?width=1080&height=1920&model=flux&seed={seed}&nologo=true&enhance=false&safe=true'
    for k in range(tries):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'rozana-reels/1.0'})
            with urllib.request.urlopen(req,timeout=180) as r: data=r.read()
            if len(data)>20000 and data[:3]==b'\xff\xd8\xff' or data[:4]==b'\x89PNG':
                open(out,'wb').write(data); return True
            print('bad image response',len(data))
        except Exception as e: print('image attempt',k+1,'failed:',e)
        time.sleep(20*(k+1))
    return False
def main(path,cache):
    P=json.load(open(path)); os.makedirs(cache,exist_ok=True)
    cast=P.get('cast',{}); base_seed=int(hashlib.md5(P.get('title','x').encode()).hexdigest()[:6],16)%100000
    ok=0
    for i,sc in enumerate(P['scenes']):
        desc=sc.get('ai')
        if not desc: continue
        for name,look in cast.items(): desc=desc.replace('{'+name+'}',look)
        prompt=f'{STYLE}. Scene: {desc}'
        out=os.path.join(cache,f'p{P.get("part",1)}s{i}.jpg')
        if not os.path.exists(out):
            if i or ok: time.sleep(16)        # free tier: one request every 15 s
            if not gen(prompt,base_seed+i,out): print('scene',i,'falls back to the drawn style'); continue
        sc['image']=out; ok+=1; print('scene',i,'image ok')
    o=path[:-5]+'.ai.json'; json.dump(P,open(o,'w'),ensure_ascii=False,indent=1); print(o,ok,'images')
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
