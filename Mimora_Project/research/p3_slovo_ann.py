import io, zipfile, urllib.request, sys, csv, json
from pathlib import Path
UA={'User-Agent':'Mozilla/5.0'}
RAW=Path(r'C:\Users\user\Desktop\translator\research\raw'); RAW.mkdir(exist_ok=True,parents=True)
class HttpFile(io.RawIOBase):
    def __init__(s,url,size): s.url=url; s.size=size; s.pos=0; s.bytes_fetched=0; s.reqs=0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.pos
    def seek(s,off,whence=0):
        s.pos = off if whence==0 else (s.pos+off if whence==1 else s.size+off); return s.pos
    def read(s,n=-1):
        if n<0 or s.pos+n>s.size: n=s.size-s.pos
        if n<=0: return b''
        h=dict(UA); h['Range']='bytes=%d-%d'%(s.pos,s.pos+n-1)
        d=urllib.request.urlopen(urllib.request.Request(s.url,headers=h),timeout=60).read()
        s.pos+=len(d); s.bytes_fetched+=len(d); s.reqs+=1; return d
    def readinto(s,b):
        d=s.read(len(b)); b[:len(d)]=d; return len(d)
URL='https://rndml-team-cv.obs.ru-moscow-1.hc.sbercloud.ru/datasets/slovo/slovo.zip'
f=HttpFile(URL,15859423276)
z=zipfile.ZipFile(io.BufferedReader(f,buffer_size=1<<20))
names=z.namelist(); print('entries',len(names),'fetched MB',f.bytes_fetched/1e6,'reqs',f.reqs)
print(names[:5]); print([n for n in names if not n.endswith('.mp4')][:10])
ann=[n for n in names if n.endswith('annotations.csv')]
print(ann)
if ann:
    d=z.read(ann[0]); (RAW/'slovo_annotations.csv').write_bytes(d); print('annotations bytes',len(d),'total fetched MB',f.bytes_fetched/1e6)
