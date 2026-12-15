"""Print your Page ID, a never-expiring Page token and the linked Instagram ID.
python3 tools/find_ids.py APP_ID APP_SECRET SHORT_USER_TOKEN   (run once; see SETUP.md)"""
import sys,requests
V='v25.0'; app,sec,tok=sys.argv[1:4]
lt=requests.get(f'https://graph.facebook.com/{V}/oauth/access_token',params={'grant_type':'fb_exchange_token','client_id':app,'client_secret':sec,'fb_exchange_token':tok}).json()
if 'access_token' not in lt: sys.exit(f'exchange failed: {lt}')
pages=requests.get(f'https://graph.facebook.com/{V}/me/accounts',params={'access_token':lt['access_token'],'fields':'id,name,access_token,instagram_business_account'}).json()
for p in pages.get('data',[]):
    print('\nPAGE:',p['name']); print('FB_PAGE_ID =',p['id']); print('FB_PAGE_TOKEN =',p['access_token'])
    print('IG_USER_ID =',(p.get('instagram_business_account') or {}).get('id','(no Instagram business account linked to this page)'))
