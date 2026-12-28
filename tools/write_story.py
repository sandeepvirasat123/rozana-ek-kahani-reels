"""Write the next 4-part story with Google Gemini (free API key) -> stories/DATE/part1..4.json + captions.json
Alternates: realistic everyday story / true story (researched with Google Search grounding).
Env: GEMINI_API_KEY (required), GEMINI_MODEL (optional)."""
import os,sys,json,re,glob,random,time,datetime,urllib.request,urllib.error
sys.path.insert(0,os.path.dirname(__file__)); import validate as V
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); KEY=os.environ.get('GEMINI_API_KEY','')
API='https://generativelanguage.googleapis.com/v1beta'
def req(url,body=None):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json','x-goog-api-key':KEY})
    with urllib.request.urlopen(r,timeout=300) as f: return json.load(f)
def pick_models():
    want=os.environ.get('GEMINI_MODEL','').strip()
    names=[]
    try:
        for m in req(f'{API}/models?pageSize=200').get('models',[]):
            n=m['name'].split('/')[-1]
            if 'generateContent' in m.get('supportedGenerationMethods',[]) and 'flash' in n and not any(b in n for b in('image','tts','audio','live','embedding','thinking-exp')): names.append(n)
    except Exception as e: print('list models failed:',e)
    def score(n):
        v=re.findall(r'(\d+(?:\.\d+)?)',n); ver=float(v[0]) if v else 0
        return (('preview' not in n and 'exp' not in n), 'lite' not in n, ver, 'latest' in n)
    names=sorted(set(names),key=score,reverse=True)
    return ([want] if want else [])+names[:4]+['gemini-flash-latest','gemini-2.5-flash']
def gen(prompt,json_mode=True,search=False,temp=0.9):
    last=None
    for model in pick_models():
        for attempt in range(2):
            try:
                body={'contents':[{'role':'user','parts':[{'text':prompt}]}],'generationConfig':{'temperature':temp,'maxOutputTokens':32000}}
                if json_mode: body['generationConfig']['responseMimeType']='application/json'
                if search: body['tools']=[{'google_search':{}}]
                out=req(f'{API}/models/{model}:generateContent',body)
                txt=''.join(p.get('text','') for p in out['candidates'][0]['content']['parts'])
                print('model',model,'ok'); return txt
            except urllib.error.HTTPError as e:
                last=f'{model}: {e.code} {e.read()[:300]}'; print(last)
                if e.code in(400,404): break
                time.sleep(20)
            except Exception as e: last=f'{model}: {e}'; print(last); time.sleep(10)
    raise RuntimeError('Gemini failed: '+str(last))
def past():
    titles=[]; types=[]
    for d in sorted(glob.glob(f'{ROOT}/stories/*/part1.json')):
        P=json.load(open(d)); titles.append(P.get('title','')); types.append(bool(P.get('true_story')))
    return titles,types
def main(date):
    out=f'{ROOT}/stories/{date}'
    if os.path.exists(f'{out}/part4.json'): print('story exists',out); return out
    q=sorted(glob.glob(f'{ROOT}/queue/*/part1.json'))
    if q:  # hand-written stories waiting in the queue go first
        src=os.path.dirname(q[0]); os.makedirs(out,exist_ok=True)
        for f in os.listdir(src): os.replace(f'{src}/{f}',f'{out}/{f}')
        os.rmdir(src); print('used queued story',src); return out
    titles,types=past(); true_day=(len(types)>=2 and not types[-1] and not types[-2])
    if os.environ.get('STORY_TYPE') in('true','real'): true_day=os.environ['STORY_TYPE']=='true'
    fmt=open(f'{ROOT}/STORY_FORMAT.md').read()
    ex=json.load(open(sorted(glob.glob(f'{ROOT}/stories/*/part1.json'))[-1]))
    facts=''
    if true_day:
        topics=[t.strip() for t in open(f'{ROOT}/tools/true_topics.txt') if t.strip() and not t.startswith('#')]
        used=' '.join(titles); fresh=[t for t in topics if t.split('|')[0].strip() not in used] or topics
        topic=random.Random(date).choice(fresh)
        try:
            facts=gen(f'Using Google Search, give accurate, verified facts about: {topic}. In English. List: full names, place, years/dates, key events in order, numbers, and 1-2 well-documented quotes if any. Only facts you can verify. Plain text, max 400 words.',json_mode=False,search=True,temp=0.2)
        except Exception as e:
            print('research failed, using realistic story instead:',e); true_day=False
    kind=('TRUE STORY about: '+topic+'\nVerified facts (use ONLY these facts, do not invent events, dates or quotes for real people; narrate instead of inventing dialogue for real people):\n'+facts) if true_day else \
        'REALISTIC everyday Indian life story (original, believable, no fantasy/ghosts). Pick a fresh theme: family, village, school, work, honesty, kindness, struggle and success, siblings, friendship, elders, farmers, small business, sports.'
    prompt=f'''You write daily Hindi story reels for the Facebook/Instagram page "Rozana Ek Kahani" (all ages).
Write ONE story in 4 parts as JSON for the engine described below. Each part 4-5 scenes, 35-45 seconds (350-500 characters of speech in total, max 2-3 short lines per scene). HOOK FIRST: the first spoken line of every part (under 10 words) must be the most gripping moment, a shock, a question or a conflict; never start with 'एक गाँव में…' or a place description. Parts 2-4 start right inside the tension left by the previous part. Each part has "hook": 3-6 Hindi words shown big on screen in the first 2 seconds. Parts 1-3 end on a sharp cliffhanger question; part 4 ends with an unexpected twist and a shareable moral. Choose a relatable emotional everyday Indian family story with a clear injustice or danger and suspense every 8-10 seconds; the first two lines of parts 2-4 explain the situation for a new viewer. Each part also has \"ask\": a short question that makes viewers comment (e.g. आप होते तो क्या करते?). In ai picture descriptions name the shot (close-up for emotion), the facial expression and mood lighting.
{kind}

Already used titles (never repeat): {', '.join(titles[-60:])}

ENGINE FORMAT:
{fmt}

EXAMPLE part (style reference):
{json.dumps(ex,ensure_ascii=False)}

Return ONLY a JSON object:
{{"title":"Hindi title","file":"ASCII title for filename","cast":{{"KEY":"English look description of each main person (age, hair, clothes)"}},"true_story":{str(true_day).lower()},"mood":"hopeful",
 "moral":"Hindi moral (2 short lines with \\n)","moral_spoken":"same, one line",
 "captions":["Instagram caption part 1 (Hindi, 1-2 lines, emojis ok)","part 2","part 3","part 4"],
 "hashtags":"#RozanaEkKahani #HindiStory ...(6-8 tags)",
 "parts":[{{"mood":"..","hook":"3-6 Hindi words","ask":"comment question","scenes":[...]}},{{...}},{{...}},{{...}}]}}
Rules: every scene also has "ai": an English picture description using {{KEY}} for people (3D picture style). Hindi in Devanagari for text/show. Characters keep the same kind+cloth across parts. Use only listed bg/fx/sfx/props/poses/exprs. x between 150 and 950. No emoji or rupee sign inside text/show.'''
    for attempt in range(3):
        try:
            raw=gen(prompt); raw=raw[raw.find('{'):raw.rfind('}')+1]; S=json.loads(raw)
            parts=S['parts']; assert len(parts)>=4
            os.makedirs(out,exist_ok=True)
            for i,p in enumerate(parts[:4],1):
                P={'title':S['title'],'file':S.get('file'),'true_story':true_day,'mood':p.get('mood',S.get('mood')),'hook':p.get('hook'),'ask':p.get('ask'),'cast':S.get('cast',{}),'scenes':p['scenes']}
                if i==4: P['moral']=S.get('moral',''); P['moral_spoken']=S.get('moral_spoken','')
                P=V.fix_part(P,i,4); json.dump(P,open(f'{out}/part{i}.json','w'),ensure_ascii=False,indent=1)
            caps=[V.BAD.sub('',c) if False else c for c in S.get('captions',[])][:4]
            while len(caps)<4: caps.append(S['title']+f' भाग {len(caps)+1}')
            json.dump({'title':S['title'],'true_story':true_day,'captions':caps,'hashtags':S.get('hashtags','#RozanaEkKahani #HindiStory #KahaniReels')},open(f'{out}/captions.json','w'),ensure_ascii=False,indent=1)
            if facts: open(f'{out}/facts.txt','w').write(facts)
            print('wrote',out,S['title']); return out
        except Exception as e:
            print('attempt',attempt+1,'failed:',e)
    raise SystemExit('could not write a valid story')
if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5,minutes=30))).strftime('%Y-%m-%d'))
