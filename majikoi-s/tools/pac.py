"""本作的 PAC 索引、脚本字符串区与配置表读写。"""
from collections import Counter
import heapq, itertools, struct, zlib

def n(d,p=0):return struct.unpack_from('<I',d,p)[0]

def pos(d,is_s):
 p=n(d)*8+4
 if is_s:p+=4+8*n(d,p)
 return p

def split(d,is_s=True):
 p=pos(d,is_s);total=n(d,p)
 assert p+4<=len(d) and total<100000
 v=d[p+4:].split(b'\0',total)
 assert len(v)==total+1
 return v[:-1]

def indexpac(b):
 size=n(b,len(b)-4)
 bits=iter((v>>i & 1)^1 for v in b[-4-size:-4] for i in range(7,-1,-1))
 def tree():
  if next(bits):return tree(),tree()
  return sum(next(bits)<<i for i in range(7,-1,-1))
 root=tree();out=bytearray()
 for i in range(n(b,4)*76):
  q=root
  while isinstance(q,tuple):q=q[next(bits)]
  out.append(q)
 return [(out[i:i+64].split(b'\0')[0].decode('cp932'),*struct.unpack_from('<III',out,i+64)) for i in range(0,len(out),76)]

def compress_index(raw):
    serial = itertools.count()
    pool = [(freq, next(serial), code) for code, freq in sorted(Counter(raw).items())]
    heapq.heapify(pool)
    while len(pool) > 1:
        left, right = heapq.heappop(pool), heapq.heappop(pool)
        heapq.heappush(pool, (left[0]+right[0], next(serial), (left[2], right[2])))
    book = {}
    def emit(node, prefix):
        if isinstance(node, int):
            book[node] = prefix
            return '0' + format(node, '08b')
        return '1' + emit(node[0], prefix+'0') + emit(node[1], prefix+'1')
    tree = emit(pool[0][2], '')
    payload = tree + ''.join(book[ch] for ch in raw)
    payload += '0' * ((-len(payload)) % 8)
    return bytes(int(payload[at:at+8], 2)^255 for at in range(0, len(payload), 8))

def unpack(raw):
    records = indexpac(raw)
    result = {}
    expected = 12
    for name, offset, length, packed in records:
        assert name not in result and expected == offset, (name, expected, offset)
        part = raw[offset:offset+packed]
        data = zlib.decompress(part)
        assert len(data) == length
        result[name] = data
        expected += packed
    assert expected == len(raw)-4-n(raw,len(raw)-4)
    return result

def repack(raw, replacements):
    records = indexpac(raw)
    assert raw[:4] == b'PAC\0' and n(raw,8) in (3,4)
    assert replacements.keys() <= {entry[0] for entry in records}
    output_data = bytearray(raw[:12])
    directory = bytearray()
    for name, offset, length, packed in records:
        if name in replacements:
            data = replacements[name]
            length = len(data)
            part = zlib.compress(data, 6)
        else:
            part = raw[offset:offset+packed]
        filename = name.encode('cp932')
        assert len(filename) < 64
        directory += struct.pack('<64sIII', filename, len(output_data), length, len(part))
        output_data += part
    coded = compress_index(directory)
    output_data += coded + struct.pack('<I', len(coded))
    assert [entry[0] for entry in indexpac(output_data)] == [entry[0] for entry in records]
    return bytes(output_data)

def segments(data):
    end = pos(data,True) + 4
    strings = split(data)
    tail = end + sum(len(text)+1 for text in strings)
    return data[:end], strings, data[tail:]

def dat(raw):
    count=n(raw)
    assert 1<=count<=800
    types=struct.unpack_from('<'+'I'*count,raw,4)
    assert set(types) <= {1,2}
    p=4+4*count
    rows=[]
    while p<len(raw):
        row=[]
        for kind in types:
            if kind==1:
                q=raw.index(b'\0',p)
                row.append((p,q,raw[p:q].decode('cp932')))
                p=q+1
            else:
                row.append((p,p+4,struct.unpack_from('<i',raw,p)[0]))
                p+=4
        rows.append(row)
    assert p==len(raw)
    return rows
