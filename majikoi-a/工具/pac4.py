"""NeXAS PAC v4。目录用高位在前的哈夫曼码，PNG 按原包直存，脚本及 DAT 独立用 zlib。"""
from collections import Counter
from heapq import heapify, heappush, heappop
from pathlib import Path
from struct import pack
import zlib

def index_bytes(entries):
    pairs=[(freq,key,key) for key,freq in sorted(Counter(entries).items())]
    heapify(pairs)
    serial=256
    assert len(pairs)>1
    while len(pairs)>1:
        a,_,left=heappop(pairs)
        b,_,right=heappop(pairs)
        heappush(pairs,(a+b,serial,(left,right)))
        serial+=1
    codes={}
    bits=[]
    def save(node,code):
        if type(node)==int:
            bits.append('0'+format(node,'08b'))
            codes[node]=code
        else:
            bits.append('1')
            save(node[0],code+'0')
            save(node[1],code+'1')
    save(pairs[0][-1],'')
    stream=''.join(bits)+''.join(codes[b] for b in entries)
    stream+='0'*(-len(stream)%8)
    return bytes(int(stream[i:i+8],2)^255 for i in range(0,len(stream),8))

def archive(entries,path):
    assert len(entries)>0 and len(entries)==len({k.lower() for k in entries})
    data=bytearray(pack('<4sII',b'PAC\0',len(entries),4))
    index=bytearray()
    for name in sorted(entries,key=lambda s:s.encode('cp932')):
        key=name.encode('cp932')
        assert len(key)<64 and b'\0' not in key and Path(name).name==name
        raw=entries[name]
        comp=raw if name.endswith('.png') else zlib.compress(raw,6)
        if len(comp)==len(raw) and comp!=raw:comp=raw
        if name.endswith('.bin'):assert len(comp)<len(raw)
        index.extend(pack('<64sIII',key,len(data),len(raw),len(comp)))
        data.extend(comp)
    tail=index_bytes(index)
    assert len(tail)<len(index)
    path.write_bytes(data+tail+pack('<I',len(tail)))
