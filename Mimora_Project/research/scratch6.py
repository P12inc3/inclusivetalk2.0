import re, urllib.request
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=25).read().decode('utf8','replace')
    except Exception as e: return 'FAIL %s'%e
def txt(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
b='https://www.sign-lang.uni-hamburg.de/lr/compendium/'
for p in ['lex/aslsignbank.html','lex/rsllexvar.html','corpus/rslcorpus.html']:
    h=get(b+p); print('=====',p)
    for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]*[Ll]icen[^<]*)<',h): print(m.group(1),m.group(2))
t=txt(get(b+'lex/aslsignbank.html')); print(t[170:1800])
for u in ['https://rsl-research-explore.garagemca.org/','https://aslsignbank.haskins.yale.edu/']:
    h=get(u); print('=====',u,len(h)); print(txt(h)[:1200])
    for m in list(re.finditer(r'(?i)licen[sc]e|creative commons|CC[ -]BY',txt(h)))[:3]: print(' >>',txt(h)[max(0,m.start()-150):m.end()+200])
