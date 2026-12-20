"""《コンチェルトノート》专用。运行 python tools/打包.py，使用 Python 3.10+ 标准库。"""
from pathlib import Path
import json
import re
import struct
import zlib
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
from zipfile import ZipFile
from hashlib import sha256

DRAFT = ROOT.parent / "剧情"
TEMPLATES = ROOT / "模板.zip"

# 译稿对应原脚本的段落。分支、语音和演出指令由原脚本保留。
choice=re.compile(r'^\[seladd\s+text="([^"]*)"')
ruby=re.compile(r"\[([^\[\]'\s=]+)'([^\[\]'\s=]+)\]")
tag=re.compile(r'\[[^\[\]\r\n]*\]')
def visible(line):
    return tag.sub('',ruby.sub(r'\1',line)).strip()

def segments(text):
    lines=text.splitlines()
    i=0
    speaker=''
    while i<len(lines):
        start=i
        line=lines[i]
        i+=1
        m=choice.match(line)
        if m:
            speaker=''
            yield start,i,'choice','',m[1]
        elif line.startswith('*') and '|' in line and line.partition('|')[2].strip():
            speaker=''
            yield start,i,'label','',line.partition('|')[2]
        elif line.startswith('【') and line.endswith('】'):
            speaker=line
        elif line.lstrip().startswith((';','@','*','#','//')) or not visible(line):
            continue
        else:
            while i<len(lines) and not lines[i].lstrip().startswith(('【',';','@','*','#','//')) and visible(lines[i]):
                i+=1
            yield start,i,'speech' if speaker else 'text',speaker,'\n'.join(lines[start:i])
            speaker=''

def template(text):
    return [dict(line=a+1,end=b,kind=kind,speaker=speaker,ja=ja,zh='')
            for a,b,kind,speaker,ja in segments(text)]


def fields(i, row):
    kind = {'text':'narration', 'speech':'dialogue'}.get(row['kind'], row['kind'])
    result = {'id': f'{i:04d}', 'type': kind}
    if row['speaker']:
        result['speaker'] = row['speaker'][1:-1]
    result['ja'] = row['ja']
    result['zh'] = ''
    return result


def render(i, row):
    return '- ' + '\n  '.join(key + ': ' + json.dumps(value, ensure_ascii=False)
                              for key, value in fields(i, row).items())


def load_rows(path, text):
    # 仅允许改动模板中的 zh 值。固定使用双引号，避免引入 YAML 运行依赖。
    rows = template(text)
    lines = iter((n, line.rstrip()) for n, line in
                 enumerate(path.read_text('utf-8-sig').splitlines(), 1) if line.strip())
    for i, row in enumerate(rows, 1):
        for expected in render(i, row).splitlines():
            n, line = next(lines, (None, ''))
            if expected == '  zh: ""' and line.startswith('  zh: '):
                try:
                    zh = json.loads(line[6:])
                    if not isinstance(zh, str):
                        raise ValueError
                except ValueError:
                    raise ValueError(f'第 {n} 行的 zh 应为双引号字符串') from None
                row['zh'] = zh
            elif expected != line:
                raise ValueError(f'第 {i:04d} 条与原稿不符，期望 {expected}')
    if next(lines, None) is not None:
        raise ValueError('译稿中有多余条目')
    return rows


def apply(text,rows):
    lines=text.splitlines(keepends=True)
    count=0
    for src in reversed(rows):
        zh=src['zh']
        if not zh:continue
        if any(x in zh for x in '\r\x00') or any(not x.strip() or x.lstrip().startswith((';','@','*','#','//','【')) for x in zh.split('\n')):
            raise ValueError(f"检测到空行或控制指令，原稿行号 {src['line']}")
        a,b=src['line']-1,src['end']
        ja=src['ja']
        end=lines[b-1][len(lines[b-1].rstrip('\r\n')):]
        if src['kind'] in ('choice','label'):
            if any(x in zh for x in '\n[]|"\'\\'):raise ValueError(f'选项含特殊字符，原稿行号 {a+1}')
            if src['kind']=='choice':
                line=lines[a]
                left,right=choice.match(line).span(1)
                line=line[:left]+zh+line[right:]
                line=re.sub(r'(f\.answer_[abc]=")'+re.escape(ja)+'"',lambda m:m[1]+zh+'"',line)
                lines[a]=line
            else:lines[a]=lines[a].partition('|')[0]+'|'+zh+end
        else:
            if (tag.findall(ruby.sub(r'\1',ja))!=tag.findall(zh)
                or any(x in tag.sub('',zh) for x in '[]')):
                raise ValueError(f"行内指令与原稿不一致，原稿行号 {a+1}")
            lines[a:b]=[zh.replace('\n','\r\n')+end]
        count+=1
    return ''.join(lines),count


def restore(path, template, expected_hash):
    # 原文存放在 YAML。按编号把日文填回演出模板，再按原稿校验对话、标签和分支。
    ja = [json.loads(s[6:]) for s in path.read_text('utf-8-sig').splitlines() if s.startswith('  ja: ')]
    text = re.sub(r'\x00(\d+)\x00', lambda m: ja[int(m[1])-1].replace('\n','\r\n'), template)
    if sha256(text.encode()).hexdigest()!=expected_hash:
        raise ValueError('原文或顺序有变化，请保留 ja 和条目顺序')
    return text


def build():
    with ZipFile(TEMPLATES) as z:
        hashes = json.loads(z.read('目录.json'))
        scripts = {Path(k): z.read(k).decode() for k in hashes}
    expected = {DRAFT / p.with_suffix('.yaml') for p in scripts}
    actual = set(DRAFT.rglob('*.yaml'))
    if len(expected) != 301 or expected != actual:
        raise ValueError(f'请核对剧情文件。缺少或多出 {sorted(expected ^ actual)}')
    files = {}
    total = 0
    filled = 0
    for p in scripts:
        path = DRAFT / p.with_suffix('.yaml')
        try:
            text = restore(path, scripts[p], hashes[p.as_posix()])
            rows = load_rows(path, text)
            newtext, count = apply(text, rows)
            total += len(rows)
            filled += count
            if count:
                files[p.name] = newtext.encode('utf-16le')
                files[p.name] = b'\xff\xfe' + files[p.name]
        except ValueError as err:
            raise ValueError(f'{path.name} {err}') from err
    print(f'共 {len(scripts)} 份译稿，已填写 {filled} / {total} 条。')
    if not files:
        print('译文全空，未写入补丁。')
        return
    # 旧引擎按系统代码页读取无 BOM 的文本，中文系统会把「夕」等资源名读错。
    # 同一份补丁带上转为 UTF-16LE 的界面、立绘定义及配套脚本。
    from 打包界面 import build_ui, UTF8_CSV
    compat = build_ui()
    names = {name.casefold() for name in files}
    if any(
        Path(name).name != name or name.casefold() in names or (name not in UTF8_CSV and not raw.startswith(b'\xff\xfe'))
        for name, raw in compat.items()
    ):
        raise ValueError('请检查界面模板.zip 的文件数、名称和编码')
    files.update(compat)
    data = package(files)
    output = ROOT.parent / '发布' / 'patch.xp3'
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(data)
    print(f'已回读验证 {len(files) - len(compat)} 份剧情和 {len(compat)} 份界面及免转区文本，输出到 {output}。')
    return output


# Format reference and adapted Cx logic:
# https://github.com/morkt/GARbro/blob/master/ArcFormats/KiriKiri/KiriKiriCx.cs
# Concerto Note profile from ArcFormats/Resources/Formats.dat
# Copyright (C) 2014-2016 by morkt
# 
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to
# deal in the Software without restriction, including without limitation the
# rights to use, copy, modify, merge, publish, distribute, sublicense, and/or
# sell copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
# 
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
# 
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
# IN THE SOFTWARE.

def xor(b,k):return b.translate(tables[k])
tables=[bytes(i^k for i in range(256)) for k in range(256)]


if not __debug__:
    raise RuntimeError('请勿禁用 Python 校验')
MASK=0xffffffff
with ZipFile(TEMPLATES) as templates:
    table=struct.unpack('<1024I',templates.read('concerto.bin'))

def lookup(i):
    return table[i & 1023]

class Overflow(Exception):
    pass

@lru_cache(maxsize=128)
def expression(seed):
    # Build arithmetic expressions only. The generator keeps its state on retries.
    def random32():
        nonlocal seed
        prev=seed
        seed=(1103515245*seed+12345)&MASK
        return seed ^ ((prev<<16)&MASK) ^ (prev>>16)
    def take(n):
        nonlocal space
        space-=n
        if space<0: raise Overflow
    def node(depth,binary):
        if depth==1:
            code=(2,0,1)[random32()%3]
            if code==1:
                take(2)
                return ('x',)
            take(7 if code==2 else 1)
            x=random32()
            take(4)
            return ('v',lookup(x) if code==2 else x)
        if binary:take(1)
        left=node(depth-1,random32()&1)
        if binary:
            take(2)
            right=node(depth-1,random32()&1)
            code=(0,2,4,3,1,5)[random32()%6]
            take((9,9,2,4,3,2)[code]+1)
            return ('b',code,left,right)
        code=(0,6,2,4,5,1,3,7)[random32()%8]
        v=0
        if code>=6:
            sign=-1 if code==7 and not random32()&1 else 1
            take(1)
            v=random32()*sign
            take(4)
        else:
            take((2,1,2,1,13,21)[code])
        return ('u',code,left,v)
    for depth in range(5,0,-1):
        space=128-9
        try:
            result=node(depth,True)
            take(6)
            return result
        except Overflow:
            pass
    raise ValueError("Invalid format profile")

def value(tree,x):
    kind=tree[0]
    if kind=='x':return x
    if kind=='v':return tree[1]
    _,op,l,r=tree
    a=value(l,x)
    if kind=='b':
        b=value(r,x)
        return (b>>(a&15),b<<(a&15),a+b,a-b,a*b,b-a)[op]&MASK
    swap=((a&0xaaaaaaaa)>>1)|((a&0x55555555)<<1)
    return (~a,a-1,-a,a+1,lookup(a),swap,a^r,a+r)[op]&MASK

def transform(data,h):
    split=(h&423)+1226
    out=bytearray(data)
    for lo,hi,key in [(0,min(split,len(data)),h),(split,len(data),h^(h>>16))]:
        if lo>=hi:continue
        tree=expression(key&127)
        a=value(tree,key>>7)
        b=value(tree,(key>>7)^MASK)
        i,j=b>>16,b&65535
        if i==j:j+=1
        out[lo:hi]=xor(out[lo:hi],(a&255) or 1)
        if lo<=i<hi:out[i]^=(a>>8)&255
        if lo<=j<hi:out[j]^=(a>>16)&255
    return bytes(out)

def chunk(tag,b):
    return struct.pack('<4sQ',tag,len(b))+b

def package(files):
    import io
    out=io.BytesIO()
    out.write(b'XP3\r\n \n\x1a\x8bg\x01'+bytes(8))
    entries=[]
    for name,raw in files.items():
        h=zlib.adler32(raw)
        packed=zlib.compress(transform(raw,h),9)
        if transform(zlib.decompress(packed),h) != raw:
            raise ValueError(f'{name} 打包回读失败')
        label=name.encode('utf-16le')
        info=struct.pack('<IQQH',0x80000000,len(raw),len(packed),len(label)//2)+label
        seg=struct.pack('<IQQQ',1,out.tell(),len(raw),len(packed))
        entries.append(chunk(b'File',chunk(b'info',info)+chunk(b'segm',seg)+chunk(b'adlr',struct.pack('<I',h))))
        out.write(packed)
    pos=out.tell()
    table=b''.join(entries)
    encoded=zlib.compress(table,9)
    out.write(struct.pack('<BQQ',1,len(encoded),len(table))+encoded)
    out.seek(11)
    out.write(struct.pack('<Q',pos))
    return out.getvalue()


if __name__ == '__main__':
    build()
