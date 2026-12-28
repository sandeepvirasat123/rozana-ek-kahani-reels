"""Check and auto-repair a story part JSON so the engine can always render it."""
import re,json,sys
BGS={'village','town','street','field','terrace','river','bridge','school','station','hill','hillwork','hillcut','room','kitchen','classroom','hospital','office','note','stage','bokeh'}
TIMES={'day','morning','sunset','night'}; CAMS={'in','out','left','right','still','shake','sway'}
FX={'clouds','birds','kites','stars','sparkles','rain','fireflies','motes','confetti','leaves'}
SFX={'knock','snap','whoosh','bell','thunder','cheer','horn','heartbeat','door','phone','hammer'}
KINDS={'girl','boy','woman','man','oldman','oldwoman'}
POSES={'stand','wave','raise','hold','point','pray','facepalm','think'}
EXPRS={'happy','sad','cry','joy','surprised','angry','neutral','closed'}
PROPS={'hammer','rocks','kite','book','bag','cycle','lantern','trophy','letter','phone','flowers','pot','cot','table','chair','plant','stall','sign','lamp','medal','tiffin','bat','ball','frame'}
VOICES={'narrator','girl','boy','woman','man','man2','oldman','oldwoman'}
MOODS={'happy','hopeful','sad','tense','emotional'}
BAD=re.compile('[₹\U0001F000-\U0001FFFF☀-➿️‍]')
def clean(s): return BAD.sub('',str(s).replace('₹','रु. ')).strip()
def wrap(s,n=30):
    out=[]
    for ln in s.split('\n'):
        while len(ln)>n and ' ' in ln[:n+8]:
            cut=ln.rfind(' ',0,n+1)
            if cut<=0: cut=ln.find(' ')
            out.append(ln[:cut]); ln=ln[cut+1:]
        out.append(ln)
    return '\n'.join(out[:4])
def col(c,default):
    try: c=[int(max(0,min(255,v))) for v in c][:3]; return c if len(c)==3 else default
    except Exception: return default
def fix_part(P,part,parts=4):
    P['part']=part; P['parts']=parts; P['title']=clean(P.get('title','कहानी'))[:40]
    P['file']=re.sub(r'[^A-Za-z0-9 _-]','',P.get('file') or 'Kahani').strip()[:50] or 'Kahani'
    P['mood']=P.get('mood') if P.get('mood') in MOODS else 'hopeful'; P['true_story']=bool(P.get('true_story'))
    if P.get('hook'): P['hook']=clean(P['hook'])[:34]
    else: P.pop('hook',None)
    if P.get('ask'): P['ask']=clean(P['ask'])[:40]
    else: P.pop('ask',None)
    if isinstance(P.get('cast'),dict): P['cast']={re.sub(r'[^A-Z0-9_]','',str(k).upper())[:20]:str(val)[:300] for k,val in list(P['cast'].items())[:6] if str(k).strip()}
    scenes=[]
    for sc in P.get('scenes',[])[:7]:
        s={'bg':sc.get('bg') if sc.get('bg') in BGS else 'village','time':sc.get('time') if sc.get('time') in TIMES else 'day',
           'cam':sc.get('cam') if sc.get('cam') in CAMS else 'in'}
        f=sc.get('focus',[540,1300]);
        try: s['focus']=[int(min(900,max(180,f[0]))),int(min(1500,max(1150,f[1])))]
        except Exception: s['focus']=[540,1300]
        s['fx']=[x for x in sc.get('fx',[]) if x in FX][:3]
        if s['time']=='night': s['fx']=[x for x in s['fx'] if x not in('clouds','birds','kites')]
        if sc.get('mood') in MOODS: s['mood']=sc['mood']
        if isinstance(sc.get('ai'),str) and sc['ai'].strip(): s['ai']=sc['ai'].strip()[:600]
        s['sfx']=[{'type':e['type'],'at':float(max(0,min(8,e.get('at',0))))} for e in sc.get('sfx',[]) if isinstance(e,dict) and e.get('type') in SFX][:2]
        chars=[]
        for c in sc.get('chars',[])[:4]:
            if c.get('kind') not in KINDS: continue
            d={'kind':c['kind'],'x':int(min(950,max(150,c.get('x',540)))),'pose':c.get('pose') if c.get('pose') in POSES else 'stand',
               'expr':c.get('expr') if c.get('expr') in EXPRS else 'happy'}
            if 'cloth' in c: d['cloth']=col(c['cloth'],None) or [52,110,200]
            if c.get('back'): d['back']=True
            if c.get('mustache') is False: d['mustache']=False
            chars.append(d)
        chars.sort(key=lambda c:c['x'])
        for i in range(1,len(chars)):
            if chars[i]['x']-chars[i-1]['x']<170: chars[i]['x']=min(980,chars[i-1]['x']+170)
        s['chars']=chars
        props=[]
        for p in sc.get('props',[])[:4]:
            if p.get('type') not in PROPS: continue
            q={'type':p['type'],'s':float(min(130,max(30,p.get('s',60)))),'front':bool(p.get('front',True))}
            if 'on' in p and isinstance(p['on'],int) and 0<=p['on']<len(chars): q['on']=p['on']; q['hand']=p.get('hand') if p.get('hand') in('l','r') else None
            else: q['x']=int(min(1000,max(80,p.get('x',540))));  q.update({'y':int(min(1800,max(600,p['y'])))} if 'y' in p else {})
            if q.get('hand') is None: q.pop('hand',None)
            if 'color' in p: q['color']=col(p['color'],[200,60,60])
            if p['type']=='sign':
                q['text']=clean(p.get('text',''))[:60]; q['w']=float(min(3,max(1,p.get('w',2.4)))); q['h']=float(min(2,max(.4,p.get('h',.7)))); q['fs']=int(min(60,max(24,p.get('fs',40))))
                if 'tcolor' in p: q['tcolor']=col(p['tcolor'],[255,255,255])
            props.append(q)
        s['props']=props
        if sc.get('lights'): s['lights']=[[int(l[0]),int(l[1]),int(l[2]) if len(l)>2 else 260] for l in sc['lights'][:3] if isinstance(l,list) and len(l)>=2]
        lines=[]
        for L in sc.get('lines',[])[:4]:
            t=clean(L.get('text',''))
            if not t: continue
            d={'text':t[:220]}
            if 'show' in L: d['show']=wrap(clean(L['show'])) if L['show'] else ''
            else: d['show']=wrap(t)
            w=L.get('who')
            if isinstance(w,int) and 0<=w<len(chars) and not chars[w].get('back'): d['who']=w
            if L.get('voice') in VOICES: d['voice']=L['voice']
            if L.get('style')=='note': d['style']='note'
            if isinstance(L.get('pre'),(int,float)): d['pre']=float(max(0,min(4,L['pre'])))
            lines.append(d)
        if not lines: continue
        s['lines']=lines
        if isinstance(sc.get('min'),(int,float)): s['min']=float(min(10,sc['min']))
        scenes.append(s)
    if len(scenes)<2: raise ValueError(f'part {part}: too few usable scenes')
    scenes=scenes[:6]
    for s in scenes: s['lines']=s['lines'][:3]
    n=sum(len(L['text']) for s in scenes for L in s['lines'])
    if n>560: print(f'WARNING part {part}: {n} characters of speech (aim for 350-500 so the reel stays 35-45 s)')
    P['scenes']=scenes
    if part==parts:
        P['moral']=wrap(clean(P.get('moral','')) or 'हिम्मत रखो… सब मुमकिन है'); P['moral_spoken']=clean(P.get('moral_spoken') or P['moral'].replace('\n',' '))
    return P
if __name__=='__main__':
    for fn in sys.argv[1:]:
        P=json.load(open(fn)); fix_part(P,P.get('part',1),P.get('parts',4)); print(fn,'ok',len(P['scenes']),'scenes')
