import re, urllib.request
from pathlib import Path
o = Path(r'C:\Users\user\Desktop\translator\research\raw')
def get(u):
    try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=25).read().decode('utf8','replace')
    except Exception as e: return 'FAIL %s'%e
def txt(h): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',h))
base='https://www.sign-lang.uni-hamburg.de/lr/compendium/'
idx=get(base+'language/index.html'); (o/'hamburg_lang_index.html').write_text(idx,encoding='utf8')
links=sorted(set(re.findall(r'href="([^"#]+)"',idx)))
want=[l for l in links if re.search(r'(?i)russia|kazakh|american|asl|rsl|ase|rsl|krsl|ksl',l)]
print(want)
for l in want[:12]:
    u=l if l.startswith('http') else base+'language/'+l
    t=get(u); print('=====',u,len(t)); print(txt(t)[:1800])
lex=get(base+'lex/index.html'); (o/'hamburg_lex_index.html').write_text(lex,encoding='utf8'); print(len(lex)); 
print(sorted(set(re.findall(r'href="([^"#]+)"',lex)))[:80])
