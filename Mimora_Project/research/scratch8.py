import json, urllib.request
from pathlib import Path
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=30).read()
o=Path(r'C:\Users\user\Desktop\translator\research\raw')
try:
    d=json.loads(get('https://api.osf.io/v2/nodes/zpha4/files/osfstorage/'))
    for f in d['data']:
        a=f['attributes']; print(a['name'],a.get('size'),f['links'].get('download'))
        if a['name'].lower().endswith('.csv') and (a.get('size') or 0)<5_000_000:
            (o/('osf_'+a['name'])).write_bytes(get(f['links']['download'])); print('saved')
    lic=json.loads(get('https://api.osf.io/v2/nodes/zpha4/'))['data']['attributes']; print('node_license',lic.get('node_license'))
except Exception as e: print('FAIL',e)
