import csv, collections
from pathlib import Path
R=Path(r'C:\Users\user\Desktop\translator\research\raw')
rows=list(csv.DictReader(open(R/'slovo_annotations.csv',encoding='utf8'),delimiter='\t'))
print(len(rows), rows[0].keys())
c=collections.Counter(r['text'] for r in rows); print('classes',len(c)); print(c.most_common(5)); print('min/max per class',min(c.values()),max(c.values()))
print('train',collections.Counter(r['train'] for r in rows)); print('users',len({r['user_id'] for r in rows}))
multi=[t for t in c if ' ' in t]; print('multiword classes',len(multi),multi[:40])
print('letters',[t for t in c if len(t)==1])
print([t for t in c if t.lower() in ('no_event','noevent')])
print(sorted(c)[:0])
import statistics; print('median len frames',statistics.median(float(r['length']) for r in rows))
# ASL-LEX
a=list(csv.DictReader(open(R/'asl-lex'/'signdata.csv',encoding='latin-1')))
print('asl-lex rows',len(a)); print(list(a[0].keys())); print({k:a[0][k] for k in list(a[0])[:14]})
k=list(csv.DictReader(open(R/'asl-lex'/'signdataKEY.csv',encoding='latin-1')))
print(len(k)); print(k[0]); print(k[1])



