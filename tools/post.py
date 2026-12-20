"""Post one reel to the Facebook Page and Instagram account.
python3 tools/post.py VIDEO.mp4 "caption"   Env: FB_PAGE_ID, FB_PAGE_TOKEN, IG_USER_ID (optional), POST_STORIES (default 1 = also share as FB/IG Story), GRAPH_VERSION (default v25.0), DRY_RUN=1 to test."""
import os,sys,time,json,requests
V=os.environ.get('GRAPH_VERSION','v25.0'); G=f'https://graph.facebook.com/{V}'; R='https://rupload.facebook.com'
PAGE=os.environ.get('FB_PAGE_ID'); TOK=os.environ.get('FB_PAGE_TOKEN'); IG=os.environ.get('IG_USER_ID')
def ok(r,what):
    try: j=r.json()
    except Exception: j={'raw':r.text[:300]}
    if r.status_code>=400 or 'error' in j: raise RuntimeError(f'{what} failed: {r.status_code} {json.dumps(j)[:500]}')
    return j
def facebook(path,caption):
    j=ok(requests.post(f'{G}/{PAGE}/video_reels',data={'upload_phase':'start','access_token':TOK},timeout=60),'FB start'); vid=j['video_id']
    size=os.path.getsize(path)
    with open(path,'rb') as f:
        ok(requests.post(f'{R}/video-upload/{V}/{vid}',headers={'Authorization':f'OAuth {TOK}','offset':'0','file_size':str(size)},data=f,timeout=600),'FB upload')
    ok(requests.post(f'{G}/{PAGE}/video_reels',data={'upload_phase':'finish','video_id':vid,'video_state':'PUBLISHED','description':caption,'access_token':TOK},timeout=120),'FB publish')
    for _ in range(40):
        s=requests.get(f'{G}/{vid}',params={'fields':'status','access_token':TOK},timeout=30).json().get('status',{})
        if s.get('video_status') in('ready','published') or s.get('publishing_phase',{}).get('status')=='complete': break
        if s.get('video_status')=='error': raise RuntimeError(f'FB processing error {s}')
        time.sleep(15)
    print('Facebook reel posted',vid)
    cov=os.environ.get('COVER')
    if cov and os.path.exists(cov):
        try:
            with open(cov,'rb') as cf:
                r=requests.post(f'{G}/{vid}/thumbnails',data={'is_preferred':'true','access_token':TOK},files={'source':('cover.jpg',cf,'image/jpeg')},timeout=120)
            print('Facebook cover', 'set' if r.ok else f'not set: {r.text[:200]}')
        except Exception as e: print('Facebook cover not set:',e)
    try: HOSTED['url']=hosted_url(vid)
    except Exception as e: print('could not get hosted url',e)
    return vid
def fb_story(path,caption=''):
    j=ok(requests.post(f'{G}/{PAGE}/video_stories',data={'upload_phase':'start','access_token':TOK},timeout=60),'FB story start'); vid=j['video_id']
    size=os.path.getsize(path)
    with open(path,'rb') as f:
        ok(requests.post(f'{R}/video-upload/{V}/{vid}',headers={'Authorization':f'OAuth {TOK}','offset':'0','file_size':str(size)},data=f,timeout=600),'FB story upload')
    ok(requests.post(f'{G}/{PAGE}/video_stories',data={'upload_phase':'finish','video_id':vid,'access_token':TOK},timeout=120),'FB story publish')
    print('Facebook story posted',vid)
def ig_story(path,caption=''): return instagram(path,'',media_type='STORIES')
def _ig_wait(cid):
    for _ in range(60):
        st=requests.get(f'{G}/{cid}',params={'fields':'status_code,status','access_token':TOK},timeout=30).json()
        if st.get('status_code')=='FINISHED': return
        if st.get('status_code') in('ERROR','EXPIRED'): raise RuntimeError(f'IG processing failed {st}')
        time.sleep(10)
    raise RuntimeError('IG processing timed out')
def instagram(path,caption,media_type='REELS'):
    last=None
    for attempt in range(3):
        try: return _instagram(path,caption,media_type)
        except Exception as e:
            last=e; print(f'Instagram attempt {attempt+1} failed: {e}')
            if attempt<2: time.sleep(90)
    raise last
def _instagram(path,caption,media_type='REELS'):
    base=({'media_type':'REELS','caption':caption,'share_to_feed':'true'} if media_type=='REELS' else {'media_type':media_type})
    if media_type=='REELS':
        if os.environ.get('PUBLIC_COVER_URL'): base['cover_url']=os.environ['PUBLIC_COVER_URL']
        else: base['thumb_offset']='1200'
    size=os.path.getsize(path); err=None
    pub=os.environ.get('PUBLIC_VIDEO_URL')
    if pub:  # preferred: Instagram downloads the reel from a public link (GitHub release of a public repo)
        try:
            j=ok(requests.post(f'{G}/{IG}/media',data=base|{'video_url':pub,'access_token':TOK},timeout=60),'IG container (public url)'); cid=j['id']
            _ig_wait(cid)
            m=ok(requests.post(f'{G}/{IG}/media_publish',data={'creation_id':cid,'access_token':TOK},timeout=120),'IG publish')
            print(f'Instagram {media_type.lower()} posted',m.get('id')); return m.get('id')
        except Exception as e: print('IG public-url method failed, trying upload:',e)
    # 1) resumable upload of the local file
    try:
        j=ok(requests.post(f'{G}/{IG}/media',data=base|{'upload_type':'resumable','access_token':TOK},timeout=60),'IG container'); cid=j['id']
        uri=j.get('uri') or f'{R}/ig-api-upload/{V}/{cid}'
        with open(path,'rb') as f: body=f.read()
        ok(requests.post(uri,headers={'Authorization':f'OAuth {TOK}','offset':'0','file_size':str(size),'Content-Type':'application/octet-stream'},data=body,timeout=600),'IG upload')
        _ig_wait(cid)
    except Exception as e:
        err=e; print('IG resumable upload failed, trying hosted copy:',e)
        # 2) let Instagram fetch the same video from Facebook's copy (public CDN url of the page video)
        src=HOSTED.get('url')
        if not src: raise
        j=ok(requests.post(f'{G}/{IG}/media',data=base|{'video_url':src,'access_token':TOK},timeout=60),'IG container (url)'); cid=j['id']
        _ig_wait(cid)
    m=ok(requests.post(f'{G}/{IG}/media_publish',data={'creation_id':cid,'access_token':TOK},timeout=120),'IG publish')
    print(f'Instagram {media_type.lower()} posted',m.get('id')); return m.get('id')
def hosted_url(vid):
    for _ in range(20):
        j=requests.get(f'{G}/{vid}',params={'fields':'source','access_token':TOK},timeout=30).json()
        if j.get('source'): return j['source']
        time.sleep(15)
HOSTED={}
if __name__=='__main__':
    path,caption=sys.argv[1],sys.argv[2]
    if os.environ.get('DRY_RUN')=='1': print('DRY RUN would post',path,os.path.getsize(path),'bytes\n',caption); sys.exit()
    assert PAGE and TOK, 'FB_PAGE_ID and FB_PAGE_TOKEN secrets are required'
    errs=[]
    st=os.environ.get('POST_STORIES','1')=='1'; only=os.environ.get('ONLY','both')
    done=os.environ.get('DONE','').split(); markf=os.environ.get('MARK_FILE'); part=os.environ.get('PART','?')
    fb=only in('both','facebook') and 'fb' not in done; ig=only in('both','instagram') and bool(IG) and 'ig' not in done
    if 'fb' in done: print('Facebook already posted for this part: skipping')
    if 'ig' in done: print('Instagram already posted for this part: skipping')
    def mark(p):
        if markf: open(markf,'a').write(f'p{part} {p}\n')
    if ig and not fb and os.environ.get('FB_VIDEO_ID'):
        try: HOSTED['url']=hosted_url(os.environ['FB_VIDEO_ID'])
        except Exception as e: print('hosted url failed',e)
    for name,fn,need in (('facebook reel',facebook,fb),('instagram reel',instagram,ig),('facebook story',fb_story,st and fb),('instagram story',ig_story,st and ig)):
        if not need: print('IG_USER_ID not set: skipping Instagram'); continue
        try:
            fn(path,caption)
            if name=='facebook reel': mark('fb')
            if name=='instagram reel': mark('ig')
        except Exception as e:
            print(f'{name} ERROR: {e}')
            if 'story' not in name: errs.append(name)
    if errs: sys.exit(1)
