"""Read-only: collect reel stats from the Facebook Page and Instagram account -> analytics/report.json
Env: FB_PAGE_ID, FB_PAGE_TOKEN, IG_USER_ID"""
import os,json,time,requests,datetime
V='v25.0'; G=f'https://graph.facebook.com/{V}'; PAGE=os.environ['FB_PAGE_ID']; TOK=os.environ['FB_PAGE_TOKEN']; IG=os.environ.get('IG_USER_ID')
def get(path,**p):
    p['access_token']=TOK
    try: return requests.get(f'{G}/{path}',params=p,timeout=60).json()
    except Exception as e: return {'error':str(e)}
out={'generated':datetime.datetime.utcnow().isoformat(),'facebook':[],'instagram':[],'errors':[]}
# ---- Facebook reels
r=get(f'{PAGE}/video_reels',fields='id,description,created_time,length,permalink_url',limit=60)
if 'error' in r: out['errors'].append(['fb video_reels',r['error']])
for v in r.get('data',[]):
    row={k:v.get(k) for k in('id','created_time','length','permalink_url')}; row['caption']=(v.get('description') or '')[:120]
    ins=get(f"{v['id']}/video_insights")
    if 'error' in ins: row['insights_error']=ins['error'].get('message') if isinstance(ins['error'],dict) else ins['error']
    for m in ins.get('data',[]):
        val=(m.get('values') or [{}])[0].get('value'); row[m['name']]=val
    eng=get(v['id'],fields='likes.summary(true).limit(0),comments.summary(true).limit(0)')
    row['likes']=((eng.get('likes') or {}).get('summary') or {}).get('total_count'); row['comments']=((eng.get('comments') or {}).get('summary') or {}).get('total_count')
    out['facebook'].append(row)
# page followers
pg=get(PAGE,fields='followers_count,fan_count,name'); out['page']=pg
# ---- Instagram reels
if IG:
    r=get(f'{IG}/media',fields='id,caption,timestamp,media_type,media_product_type,like_count,comments_count,permalink',limit=60)
    if 'error' in r: out['errors'].append(['ig media',r['error']])
    for m in r.get('data',[]):
        row={k:m.get(k) for k in('id','timestamp','media_product_type','like_count','comments_count','permalink')}; row['caption']=(m.get('caption') or '')[:120]
        ins=get(f"{m['id']}/insights",metric='views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time,ig_reels_video_view_total_time')
        if 'error' in ins: row['insights_error']=ins['error'].get('message') if isinstance(ins['error'],dict) else ins['error']
        for x in ins.get('data',[]): row[x['name']]=(x.get('values') or [{}])[0].get('value', x.get('total_value',{}).get('value'))
        out['instagram'].append(row)
    acct=get(IG,fields='followers_count,media_count,username'); out['ig_account']=acct
os.makedirs('analytics',exist_ok=True)
json.dump(out,open('analytics/report.json','w'),ensure_ascii=False,indent=1)
print('facebook reels:',len(out['facebook']),'instagram media:',len(out['instagram']),'errors:',out['errors'][:2])
