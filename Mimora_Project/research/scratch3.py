import re, urllib.request, json, ssl
from pathlib import Path
o = Path(r'C:\Users\user\Desktop\translator\research\raw')
def get(u, n=None, binary=False):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0 rsai-research'}), timeout=25)
        d = r.read()
        if n: (o/n).write_bytes(d)
        return d if binary else d.decode('utf8','replace')
    except Exception as e:
        return 'FAIL %s' % e
def txt(h): return re.sub(r'\s+',' ',re.sub(r'<(script|style).*?</\1>','',h,flags=re.S|re.I).__class__(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style).*?</\1>','',h,flags=re.S|re.I))))
for name,u in [('rsl_nstu','https://rsl.nstu.ru/'),('rslcorpus','https://rslcorpus.nstu.ru/'),('aslLex','https://asl-lex.org/download.html'),('aslLexHome','https://asl-lex.org/'),
 ('signingsavvy_terms','https://www.signingsavvy.com/terms'),('hamburg','https://www.sign-lang.uni-hamburg.de/lr/compendium/'),('bslcorpus','https://www.bslcorpusproject.org/'),('bslcorpus_cava','https://www.bslcorpusproject.org/cava/'),('kslr_nur','https://nur.nu.edu.kz/items/4471b440-b693-49c9-b6f1-16fdd261c0be')]:
    h = get(u, name+'.html')
    t = txt(h)
    print('=====',name,u,len(h)); print(t[:900])
    for m in list(re.finditer(r'(?i)licen[sc]e|creative commons|CC[ -]BY|non-?commercial|terms of use', t))[:4]:
        print('  >>', t[max(0,m.start()-120):m.end()+160])
# OSF ASL-LEX
for u in ['https://api.osf.io/v2/nodes/?filter[title]=ASL-LEX','https://api.osf.io/v2/nodes/3t8cb/','https://api.osf.io/v2/search/projects/?q=ASL-LEX']:
    h=get(u); print('=== OSF',u,h[:700])
