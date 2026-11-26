import re, json
from pathlib import Path
o = Path(r'C:\Users\user\Desktop\translator\research\raw')
t = (o/'slovo_license_en.txt').read_text(encoding='utf8')
for m in re.finditer(r'(?i)commercial|non-?commercial|reserved|conditions', t):
    s=max(0,m.start()-150); print('...',re.sub(r'\s+',' ',t[s:m.end()+250])); print()
    break
idx=[m.start() for m in re.finditer(r'(?i)commercial', t)]
print('commercial mentions', len(idx))
for i in idx[:5]: print('>>', re.sub(r'\s+',' ',t[max(0,i-300):i+300])); print()
c = (o/'slovo_constants.py').read_text(encoding='utf8')
ns = {}; exec(c.split('\n\n')[0] if False else c, ns)
cl = ns['classes']; words=[v for v in cl.values()]
print('classes', len(cl), 'sample', words[30:60])
Path(r'C:\Users\user\Desktop\translator\research\slovo_classes.json').write_text(json.dumps(cl,ensure_ascii=False,indent=0),encoding='utf8')
