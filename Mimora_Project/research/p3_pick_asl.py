import csv
a=list(csv.DictReader(open(r'C:\Users\user\Desktop\translator\research\raw\asl-lex\signdata.csv',encoding='latin-1')))
def f(x):
    try: return float(x)
    except: return -1
ok=[r for r in a if f(r['SignFrequency(N)'])>=10 and f(r['SignFrequency(M)'])>0]
ok.sort(key=lambda r:-f(r['SignFrequency(M)']))
print(len(ok))
print([ (r['EntryID'],round(f(r['SignFrequency(M)']),1),r['DominantTranslation'],r['LexicalClass'],r['SignType.2.0'],r['Handshape.2.0']) for r in ok[:150]])
ph=[r['EntryID'] for r in a if '_' in r['EntryID'] or ' ' in r['EntryID'] or '-' in r['EntryID']]
print(len(ph), ph[:80])
print(set(r['LexicalClass'] for r in a))
