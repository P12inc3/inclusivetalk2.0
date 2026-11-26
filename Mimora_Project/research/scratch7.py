import re, urllib.request
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=25).read().decode('utf8','replace')
    except Exception as e: return 'FAIL %s'%e
def txt(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
for u in ['https://krslproject.github.io/fluentsigners-50/','https://raw.githubusercontent.com/hukenovs/slovo/master/constants.py','https://api.github.com/repos/ai-forever/easy_sign','https://how2sign.github.io/','https://dxli94.github.io/WLASL/','https://www.microsoft.com/en-us/research/project/asl-citizen/']:
    h=get(u); t=txt(h); print('=====',u,len(h)); 
    if 'constants' in u: continue
    print(t[:700])
    for m in list(re.finditer(r'(?i)licen[sc]e|creative commons|C-UDA|non-?commercial',t))[:3]: print(' >>',t[max(0,m.start()-120):m.end()+200])
