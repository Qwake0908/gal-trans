from pathlib import Path
from collections import Counter, defaultdict
import hashlib
import json
import re
import struct
import sys
import zlib

VOICE=re.compile(r'@v[A-Za-z0-9_]+')
CONTROL=re.compile(r'@(?:[vh][A-Za-z0-9_]+|[stwm]\d+|[kn])')
KANA=re.compile(r'[ぁ-ゖァ-ヺ]')
MISSING={'system.bin','replaymode.bin','start.bin','__global.bin'}
def digest(data):
    return hashlib.sha256(data).hexdigest()
def n(b,i=0):
    return struct.unpack_from('<I',b,i)[0]

class Pac:
    def __init__(self,path):
        self.raw=b=path.read_bytes()
        self.sha=digest(b)
        assert b[:4]==b'PAC\0' and n(b,8)==4
        count=n(b,4)
        length=n(b,len(b)-4)
        bits=iter((v>>i & 1)^1 for v in b[-4-length:-4] for i in range(7,-1,-1))
        def node():
            if next(bits):
                return node(),node()
            return sum(next(bits)<<i for i in range(7,-1,-1))
        tree=node()
        buf=bytearray()
        for _ in range(76*count):
            ptr=tree
            while isinstance(ptr,tuple):
                ptr=ptr[next(bits)]
            buf.append(ptr)
        self.index={}
        end=12
        for name,off,size,packed in struct.iter_unpack('<64sIII',buf):
            file=name.partition(b'\0')[0].decode('cp932')
            assert file not in self.index and off==end and Path(file).name==file
            self.index[file]=off,size,packed
            end=off+packed
        assert len(self.index)==count and end==len(b)-length-4
    def load(self,name):
        pos,length,size=self.index[name]
        data=self.raw[pos:pos+size]
        if size!=length:data=zlib.decompress(data)
        assert len(data)==length
        return data

def split(data):
    offset=n(data)*8+4
    limit=offset+4+n(data,offset)*8
    count=n(data,limit)
    assert 0<=count<100000
    parts=data[limit+4:].split(b'\0',count)
    assert len(parts)==count+1
    return data[:limit+4],parts[:-1],parts[-1]

def rows(path):
    row={}
    for n,line in enumerate(path.read_text('utf-8-sig').splitlines(),1):
        if not line.strip() or line.lstrip().startswith('#'):continue
        if line.startswith('- '):
            if row:yield row
            row={}
        else:assert line.startswith('  '), (path,n)
        k,v=line[2:].split(': ',1)
        assert k not in row
        row[k]=json.loads(v)
    if row:yield row
"""直接读取分卷 EXE 的 RT_GROUP_ICON / RT_ICON 资源，不加载或运行程序。"""
from pathlib import Path
from struct import unpack_from,pack
from hashlib import sha256

def icon_from_exe(path):
    b=path.read_bytes()
    def u32(a):return unpack_from('<I',b,a)[0]
    def u16(a):return unpack_from('<H',b,a)[0]
    pe=u32(60)
    assert b[pe:pe+4]==b'PE\0\0'
    opt=pe+24
    size=u16(pe+20)
    sections=[unpack_from('<IIII',b,opt+size+40*j+8) for j in range(u16(pe+6))]
    def ofs(rva):
        for vs,va,length,at in sections:
            if va<=rva<va+length:return at+rva-va
        raise ValueError('资源地址不在文件中')
    root=ofs(u32(opt+(96 if u16(opt)==267 else 112)+16))
    def children(offset):
        at=root+offset
        result={}
        for j in range(u16(at+12)+u16(at+14)):
            key,pos=unpack_from('<II',b,at+16+j*8)
            result[key]=pos&0x7fffffff
        return result
    def load(index):
        where=next(iter(children(index).values()))
        rva,length=unpack_from('<II',b,root+where)
        off=ofs(rva)
        return b[off:off+length]
    top=children(0)
    items=children(top[3])
    groups=children(top[14])
    g=load(groups[next(iter(groups))])
    count=unpack_from('<H',g,4)[0]
    out=bytearray(g[:6])
    payload=bytearray()
    assert len(g)>=6+14*count
    for ix in range(count):
        ent=g[6+ix*14:6+14*(ix+1)]
        imgid=unpack_from('<H',ent,12)[0]
        img=load(items[imgid])
        assert len(img)==unpack_from('<I',ent,8)[0]
        out+=ent[:12]+pack('<I',6+16*count+len(payload))
        payload+=img
    assert count>0
    return bytes(out+payload)

