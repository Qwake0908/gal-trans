from pathlib import Path
import struct,sys,collections,json,re
from struct import unpack_from as un, pack, pack_into
if not __debug__:raise RuntimeError('请不要关闭 Python 断言')
base=Path(__file__).resolve().parents[1]
import zipfile,hashlib
archive=Path(sys.argv[1]) if len(sys.argv)>1 else base/'femme-fatale-cn-v1.0.zip'
if not archive.is_file():sys.exit('请将 Release 的 femme-fatale-cn-v1.0.zip 放到打包.cmd 旁边。')
with archive.open('rb') as file:
 if hashlib.file_digest(file,'sha256').hexdigest()!='9bae5cc4fa32cda6705531814a262284b84f3aa5bcfe07d8c3ca6cdaedad6a28':
  sys.exit('请使用 v1.0 原始发布包作为打包材料。')
with zipfile.ZipFile(archive) as z:source={k:z.read(k) for k in z.namelist()}

def acp(data,e=257,z=258,x=256):
 size=int.from_bytes(data[4:8],'big')
 out=bytearray()
 lookup=[]; i=8; nbits=9;bits=0;buf=0;num=0;codes=[]
 while len(out)<size:
  while bits<nbits:
   buf=(buf<<8)|data[i];i+=1;bits+=8
  t=buf>>(bits-nbits)
  bits-=nbits
  buf&=(1<<bits)-1
  if t in [256,257,258]:
   codes.append((t,len(out),nbits))
   if t==e:nbits+=1;continue
   if t==z:lookup=[];nbits=9;continue
   if t==x:break
  lookup.append(len(out))
  if t<256:out.append(t)
  else:
   h=t-259
   if h+1>=len(lookup):raise ValueError((t,len(lookup),num,len(out),codes[-6:]))
   start=lookup[h];stop=lookup[h+1]+1
   for a in range(start,stop):out.append(out[a])
  num+=1
 assert len(out)==size,(len(out),size,codes[-6:])
 return out

def u(a,i=0):return un('<I',a,i)[0]
def w(*xs):return pack('<%dI'%len(xs),*xs)
# ESC-ARC2 file directory per GARbro ArcFormats/Escude/ArcBIN.cs
def directory(seed):
 while True:
  s=seed^0x65AC9365
  seed=(s^((s^(s>>1))>>3)^((s^(s<<1))<<3))&0xffffffff
  yield seed
def arc(blob):
 assert blob.startswith(b'ESC-ARC2')
 seq=directory(u(blob,8))
 n=u(blob,12)^next(seq);size=u(blob,16)^next(seq)
 names=20+12*n
 end=names+size
 files={}
 for i in range(20,names,12):
  name,a,z=[x^next(seq) for x in un('<3I',blob,i)]
  key=blob[names+name:blob.index(0,names+name)].decode('cp932')
  assert a==end and key not in files,(key,end,a,z)
  end=a+z
  files[key]=blob[a:end]
 assert end==len(blob)
 return files
def read(p):
 rows=[]
 for s in p.read_text(encoding='utf8').splitlines():
  if not s or s.startswith('#'):continue
  if s.startswith('- '):rows.append({})
  k,v=s[2:].split(': ',1);rows[-1][k]=json.loads(v)
 return rows

def tables(data):
 i=4;assert data[:4]==b'mdb\0'
 while u(data,i):
  start=i
  h=u(data,i);i+=4;head=data[i:i+h];i+=h
  z=u(data,i);i+=4;rows=data[i:i+z];i+=z
  t=u(data,i);i+=4;pool=data[i:i+t];i+=t
  st=lambda a:pool[a:].split(b'\0',1)[0].decode('cp932','replace')
  fields=[(st(off),k,v) for k,v,off in struct.iter_unpack('<HHI',head[8:])]
  assert len(fields)==u(head,4)
  stride=sum(v for name,k,v in fields)
  assert z%stride==0
  yield st(u(head)),head,rows,pool,fields,stride
 assert i+4==len(data)

spec={
 'TEXT':{1:'界面文本'},'スクリプト':{6:'流程图标题'},'チャプター':{1:'章节简介'},'登場人物':{0:'姓名栏'},
 '日記':{0:'日记标题',1:'日记正文',2:'日记正文'},'シーン回想':{1:'鉴赏标题'},'ＢＧＭ':{4:'曲名'}}
def mappings():
 import csv
 db=read(Path('校润稿/资料对照.yaml'))
 with Path('校润稿/音乐鉴赏.csv').open(encoding='utf-8-sig',newline='') as f:
  for z in csv.DictReader(f):
   db.append(dict(type='曲名',id=z['音乐表序号'],key=z['键名'],zh=z['校润建议']))
 m={(z['type'],z['id']):z for z in db}
 assert len(m)==len(db)==677
 return m
def targets(name,rows,pool,fs,stride):
 for col,kind in spec.get(name,{}).items():
  for i in range(len(rows)//stride):
   pos=i*stride+sum(v for _,_,v in fs[:col])
   key=(kind,str(i)+(f'-{col}' if kind=='日记正文' else ''))
   ptr=u(rows,pos)
   yield key,pos,ptr,pool[ptr:pool.index(0,ptr)]

def compress(src):
 # ACP codeword stream. A reference is a prior phrase followed by the next byte.
 out=bytearray(b'acp\0'+pack('>I',len(src)))
 bits=acc=0;nb=9
 def push(v):
  nonlocal bits,acc
  assert v<1<<nb
  acc=acc<<nb|v;bits+=nb
  while bits>=8:
   bits-=8;out.append(acc>>bits);acc&=(1<<bits)-1
 d={};n=259;i=0
 while i<len(src):
  if n==1<<nb:
   if nb==14:
    push(258);nb=9;d.clear();n=259
   else:
    push(257);nb+=1
  v=src[i];i+=1
  while i<len(src):
   p=(v,src[i])
   if p not in d:
    d[p]=n;break
   v=d[p];i+=1
  push(v);n+=1
 push(256)
 if bits:out.append(acc<<(8-bits))
 return bytes(out)

def glyphcheck(used):
 import zlib
 font=arc(source['gfx/font/zh_cn.bin'])
 chars=collections.defaultdict(list)
 for c in sorted(used):
  if c.isspace():continue
  b=c.encode('gb18030')
  if len(b)==2:i,j=b[0]-128,b[1]-64
  else:
   assert 0x20<=ord(c)<=0x7e,(c,ord(c));i,j=0,ord(c)-32
  assert 0<=i<127 and 0<=j<192
  chars[i].append((j,c))
 misses={};same={}
 for size in range(12,33,2):
  seen=collections.defaultdict(list)
  for i,pairs in chars.items():
   png=font[f'{size:02}\\{i:03}.png']
   width,height,depth,typ=un('>IIBB',png,16)
   assert (width,height,depth,typ)==(size*16,size*12,8,3)
   a=8;stream=bytearray()
   while a<len(png):
    l=un('>I',png,a)[0]
    if png[a+4:a+8]==b'IDAT':stream.extend(png[a+8:a+8+l])
    a+=12+l
   pixels=zlib.decompress(stream)
   assert len(pixels)==height*(width+1) and not any(pixels[::width+1])
   for j,c in pairs:
    pos=(j//16*size)*(width+1)+(j%16*size)+1
    block=b''.join(pixels[o:o+size] for o in range(pos,pos+size*(width+1),width+1))
    if not any(block):misses.setdefault(size,[]).append(c)
    seen[block].append(c)
  same[size]=[''.join(v) for v in seen.values() if len(v)>=3]
 return misses,same

import csv,hashlib,zipfile
from functools import lru_cache

def enc(t):
 b=t.encode('gb18030')
 assert b.decode('gb18030')==t and b'\0' not in b and b'\r' not in b and b'\n' not in b
 assert b==b'\xaa\xa1'.join(s.encode('gbk') for s in t.split('\ue000'))
 return b
def packarc(template,files):
 seed=u(template,8)
 names=bytearray();index=bytearray();n=len(files)
 off=20+12*n+sum(len(name.encode('cp932'))+1 for name in files)
 for k,v in files.items():
  index+=w(len(names),off,len(v));names+=k.encode('cp932')+b'\0'
  off+=len(v)
 seq=directory(seed)
 header=b'ESC-ARC2'+w(seed)+b''.join(w(x^next(seq)) for x, in struct.iter_unpack('<I',w(n,len(names))+index))
 b=header+names+b''.join(files.values())
 assert len(b)==off and arc(b)==files
 return b
@lru_cache(None)
def msgrows(f):
 stem=f.split('\\')[-1][:-4]
 p=base/('附录' if f.startswith(('staff\\','z_'))else '剧情')/(stem+'.yaml')
 rows=read(p)
 assert all(r['id']==f'{stem}:{j:04d}' for j,r in enumerate(rows))
 return rows
mask=bytes(i^85 for i in range(256))
def makemsg(rows,key):
 offs=[];strings=bytearray()
 for z in rows:
  offs.append(len(strings))
  strings.extend(enc(z[key])+b'\0')
 return b'@mess:__'+w(len(rows),len(strings),*offs)+strings.translate(mask)
def checkmsg(raw,rows):
 assert raw[:8]==b'@mess:__' and u(raw,8)==len(rows)
 begin=16+len(rows)*4
 assert len(raw)==begin+u(raw,12)
 txt=bytes(c^0x55 for c in raw[begin:])
 for j,r in enumerate(rows):
  start=u(raw,16+4*j)
  stop=txt.index(0,start)
  assert stop+1==(u(raw,20+4*j) if j+1<len(rows) else len(txt))
  assert txt[start:stop].decode('gb18030')==r['zh'],r['id']
def database(data,mode,applied):
 # Preserve the complete source-language pool, table schema and every non-text field.
 out=bytearray(data[:4])
 for name,h,raw,t,fs,s in tables(data):
  rows=bytearray(raw);pool=t;end=None
  for key,pos,a,old in targets(name,raw,t,fs,s):
   if end is None:pool=bytearray(t[:a])
   else:assert end==a
   end=a+len(old)+1
   z=mapping.get(key)
   value=old
   if z:
    assert key not in applied
    applied.add(key)
    if mode=='check':assert old==enc(z['zh']),key
    if mode=='rebuild':value=enc(z['zh'])
   else:assert not old,key
   pack_into('<I',rows,pos,len(pool))
   pool.extend(value+b'\0')
  if end!=None:assert end==len(t)
  for field in (h,rows,pool):out+=w(len(field))+field
 out+=w(0)
 if mode!='rebuild':assert out==data
 return bytes(out)
mapping=mappings()
cue={z["id"]:(z["start_ms"],z["end_ms"]) for p in (base/"附录").glob("字幕_*.yaml") for z in read(p)}
assert len(cue)==208
def subfile(rows):
 text=bytearray();header=bytearray(w(len(rows)));prev=0
 for row in rows:
  a,b=cue[row['id']]
  assert prev<=a<b
  prev=b
  header+=w(a,b,4+12*len(rows)+len(text))
  text+=enc(row['zh'])+b'\0'
 file=bytes(header+text)
 assert len(file)<=65536
 return file
def originals():
 return {k:b for k,b in source.items() if k not in ('femme_fatale_chs.exe','悠刻的命运少女-汉化说明.txt')}
def make():
 payload=originals()
 for file in ['script.bin','data.bin']:
  blob=payload[file]
  items=arc(blob)
  assert packarc(blob,items)==blob
  if file=='script.bin':
   for name,b in items.items():
    if name.endswith('.001'):
     rows=msgrows(name)
     assert u(acp(b),8)==len(rows),name
     items[name]=compress(makemsg(rows,'zh'))
     checkmsg(acp(items[name]),rows)
  else:
   applied=set();source=set()
   for name,b in items.items():
    if name.startswith('db_'):
     assert database(b,'source',source)==b
     items[name]=database(b,'rebuild',applied)
   assert source==applied==mapping.keys()
  payload[file]=packarc(blob,items)
 for p in sorted((base/'附录').glob('字幕_*.yaml')):
  key='data/staff_subtitles/'+p.stem[3:]+'.bin'
  rows=read(p)
  payload[key]=subfile(rows)
 return payload
def verify_files(payload):
 old=originals()
 assert set(payload)==set(old)
 assert all(payload[k]==old[k] for k in old if k not in ('script.bin','data.bin') and not k.startswith('data/staff_subtitles/'))
 sc=arc(payload['script.bin'])
 sc0=arc(old['script.bin'])
 assert list(sc)==list(sc0) and len(sc)==416
 messages=main=files=0;used=set();seen=set()
 for k,v in sc.items():
  if k.endswith('.001'):
   rows=msgrows(k);checkmsg(acp(v),rows)
   for row in rows:
    used.update(row['zh'])
    assert row['id'] not in seen
    seen.add(row['id'])
   files+=1;messages+=len(rows)
   if not k.startswith(('staff\\','z_')):main+=len(rows)
  else:assert v==sc0[k],k
 assert (files,messages,main)==(202,32613,32377)
 db=arc(payload['data.bin']);prev=arc(old['data.bin']);applied=set()
 assert list(db)==list(prev)
 for k,b in db.items():
  if k in ['db_scripts.bin','db_localize.bin','db_sounds.bin']:
   database(b,'check',applied)
   for (n,h,r,pool,fs,s),(n0,h0,r0,p0,_,_) in zip(tables(b),tables(prev[k]),strict=True):
    assert n==n0 and h==h0 and len(r)==len(r0)
    current=bytearray(r)
    for key,idx,ptr,string in targets(n,r,pool,fs,s):
     current[idx:idx+4]=r0[idx:idx+4]
    assert current==r0
  else:assert b==prev[k]
 assert applied==mapping.keys()
 for z in mapping.values():used.update(z['zh'])
 subs=0
 for p in sorted((base/'附录').glob('字幕_*.yaml')):
  r=read(p);b=payload['data/staff_subtitles/'+p.stem[3:]+'.bin']
  assert u(b)==len(r)
  for j,z in enumerate(r):
   a,end,o=un('<III',b,4+12*j)
   assert (a,end)==cue[z['id']] and b[o:b.index(0,o)].decode('gb18030')==z['zh']
   assert sum((len(enc(x))+85)//86 for x in z['zh'].split('<r>'))<=2
   used.update(z['zh']);subs+=1
 assert subs==208
 missing,same=glyphcheck(used)
 assert not missing and not any(same.values()),(missing,same)
 return {'消息表':files,'剧情':main,'其他消息':messages-main,'演出脚本原样保留':len(sc)-files,'资料':len(applied)-20,'音乐标题':20,'字幕':subs,'非空白字符':sum(not c.isspace()for c in used),'字号':11,'补丁文件':len(payload)}

if __name__=='__main__':
 payload=make()
 print(verify_files(payload))
 out=base/'发布'/'femme-fatale-cn.zip'
 if out.resolve()==archive.resolve():sys.exit('不能覆盖输入包')
 out.parent.mkdir(exist_ok=True)
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,blob in sorted({**source,**payload}.items()):z.writestr(name,blob)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and {name:z.read(name) for name in z.namelist()}=={**source,**payload}
 print(out)
