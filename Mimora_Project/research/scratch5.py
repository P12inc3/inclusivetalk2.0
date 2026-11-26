import re, urllib.request
from pathlib import Path
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=25).read().decode('utf8','replace')
    except Exception as e: return 'FAIL %s'%e
def txt(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
b='https://www.sign-lang.uni-hamburg.de/lr/compendium/'
for p in ['language/rsl.html','language/ase.html','lex/rsllexvar.html','corpus/rslcorpus.html','lex/aslsignbank.html','lex/asllex.html','corpus/kslcorpus.html']:
    t=txt(get(b+p)); i=t.find('Corpus ⇦') if False else 0
    print('=====',p); print(t[170:2300])
