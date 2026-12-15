"""Upload the full story video to YouTube.  python3 tools/youtube.py VIDEO.mp4 captions.json
Env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, YT_PRIVACY (public|unlisted|private, default public).
Note: until your Google API project passes YouTube's audit, YouTube keeps API uploads private."""
import os,sys,json,requests,subprocess
path,capf=sys.argv[1],sys.argv[2]; C=json.load(open(capf)) if os.path.exists(capf) else {}
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',path],capture_output=True,text=True).stdout or 0)
title=C.get('title','कहानी'); tags=[t.lstrip('#') for t in C.get('hashtags','').split() if t.startswith('#')]
name=f"{title} | पूरी कहानी{' | सच्ची घटना' if C.get('true_story') else ''} | Rozana Ek Kahani"
if dur<=180: name+=' #Shorts'
desc=f"{title} — पूरी कहानी (भाग 1 से 4)\n\n"+'\n'.join(f'भाग {i+1}: {c}' for i,c in enumerate(C.get('captions',[])))+f"\n\nरोज़ एक नई कहानी के लिए Subscribe करें 🔔\n\n{C.get('hashtags','#RozanaEkKahani')}"
if os.environ.get('DRY_RUN')=='1': print('DRY RUN', name, round(dur,1), 's\n', desc); sys.exit()
tok=requests.post('https://oauth2.googleapis.com/token',data={'client_id':os.environ['YT_CLIENT_ID'],'client_secret':os.environ['YT_CLIENT_SECRET'],'refresh_token':os.environ['YT_REFRESH_TOKEN'],'grant_type':'refresh_token'},timeout=60).json()
if 'access_token' not in tok: sys.exit(f'YouTube token refresh failed: {tok}')
H={'Authorization':'Bearer '+tok['access_token']}
meta={'snippet':{'title':name[:100],'description':desc[:4900],'tags':tags[:15]+['Hindi story','kahani','Rozana Ek Kahani'],'categoryId':'24','defaultLanguage':'hi','defaultAudioLanguage':'hi'},
      'status':{'privacyStatus':os.environ.get('YT_PRIVACY','public'),'selfDeclaredMadeForKids':False}}
r=requests.post('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',headers={**H,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(os.path.getsize(path))},data=json.dumps(meta),timeout=60)
if r.status_code>=400: sys.exit(f'YouTube init failed {r.status_code} {r.text[:400]}')
with open(path,'rb') as f: u=requests.put(r.headers['Location'],headers={**H,'Content-Type':'video/mp4'},data=f,timeout=1800)
if u.status_code>=400: sys.exit(f'YouTube upload failed {u.status_code} {u.text[:400]}')
v=u.json(); print('YouTube uploaded: https://youtu.be/'+v['id'],'status:',v.get('status',{}).get('privacyStatus'),v.get('status',{}).get('uploadStatus'))
