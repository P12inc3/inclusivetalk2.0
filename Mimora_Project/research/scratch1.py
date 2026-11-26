import re, sys
from pathlib import Path
o = Path(r'C:\Users\user\Desktop\translator\research\raw')
import urllib.request
try:
    urllib.request.urlretrieve('https://raw.githubusercontent.com/hukenovs/slovo/master/license/en_us.pdf', o/'slovo_license_en.pdf')
    from pypdf import PdfReader
    t = ' '.join(p.extract_text() for p in PdfReader(o/'slovo_license_en.pdf').pages)
    (o/'slovo_license_en.txt').write_text(t, encoding='utf8'); print(t[:3500])
except Exception as e: print('LICENSE FAIL', e)
h = (o/'krsl_online.html').read_text(encoding='utf8')
print(re.findall(r'href="([^"]+)"', h))
c = (o/'slovo_constants.py').read_text(encoding='utf8')
print(c[:500])
