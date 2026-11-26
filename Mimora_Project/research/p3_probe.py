import json, re, urllib.request
from pathlib import Path
UA={'User-Agent':'Mozilla/5.0'}
def req(u, method='GET', headers=None):
    h=dict(UA); h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(u, headers=h, method=method), timeout=40)
B='https://rndml-team-cv.obs.ru-moscow-1.hc.sbercloud.ru/datasets/slovo/'
for n in ['annotations.csv','slovo.zip']:
    try:
        r=req(B+n,'HEAD'); print(n, r.status, r.headers.get('Content-Length'), r.headers.get('Accept-Ranges'))
    except Exception as e: print(n,'FAIL',e)
# OSF ASL-LEX data files
def osf(u):
    return json.loads(req(u).read())
try:
    d=osf('https://api.osf.io/v2/nodes/zpha4/files/osfstorage/')
    for f in d['data']:
        print(f['attributes']['kind'], f['attributes']['name'], f['links'].get('move'))
        if f['attributes']['kind']=='folder':
            sub=osf(f['relationships']['files']['links']['related']['href'])
            for g in sub['data']: print('   ',g['attributes']['name'],g['attributes'].get('size'),g['links'].get('download'))
except Exception as e: print('OSF FAIL',e)
try:
    n=osf('https://api.osf.io/v2/nodes/zpha4/?embed=license'); print(json.dumps(n['data']['attributes'].get('node_license'))); print(n['data']['embeds']['license'])
except Exception as e: print('lic FAIL', e)
# How2Sign sample links
h=req('https://how2sign.github.io/').read().decode('utf8','replace')
for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]{0,60})<',h):
    if re.search(r'(?i)sample|download|drive|dropbox|zip|tar|csv',m.group(1)+m.group(2)): print(m.group(1),'|',m.group(2).strip())
