"""用 SA v1.1 完整补丁和本目录的 UTF-8 译稿重建中文补丁。只需 Python 3.10+。"""
from pathlib import Path

from zipfile import ZipFile, ZIP_DEFLATED
import hashlib, re, json, sys

ROOT = Path(__file__).resolve().parents[1]
BASE = 'fault-sa-cn-v1.1.zip'
CHECKSUM = 'd3071fa36747cb609ec1d96a77983d5e2d1b58fdd4312577a4264c6ec5f6795d'
END = b'<TitleReturn>\r\n'
TOP = re.compile(rb'(?m)^\[([A-Z0-9_]+_TOP|GSIDE\d+)\]',re.I)
NL = b'\r\n'

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def scenes(game, data):
    start = 8 + int.from_bytes(data[:4], 'little') * 44
    matches = list(TOP.finditer(data[start:]))
    for i, m in enumerate(matches):
        label = re.sub('_TOP$', '', m[1].decode(), flags=re.I)
        if game == 'A' and not re.fullmatch(r'[A-H]\d{3}[\w]*|GSIDE\d+',label):
            continue
        if game == 'S' and not re.fullmatch(r'[A-C]\d{2}[\w]*',label):
            continue
        left = start + m.start()
        right = start + matches[i+1].start() if i+1 < len(matches) else len(data)
        if label in ('D370A','H070','C20'):
            right = data.rindex(END,left,right) + len(END) if label!='C20' else data.index(END,left,right)+len(END)
        check(data[right-2:right] == NL, label+' 末尾不符合预期')
        yield label,left,right

def slots(seg):
    """每个条目对应一组 (行号, 字节起点, 字节终点)。台词按等待指令分组。"""
    lines = seg.split(NL)
    clean = re.sub(rb'/\*.*?\*/',lambda m:re.sub(rb'[^\r\n]',b' ',m[0]),seg,flags=re.S)
    buf = []
    page = 0
    for i,line in enumerate(clean.split(NL)):
        text = line.split(b'//')[0]
        v = text.strip().rstrip(b'\0')
        if not v or v.startswith(b'['):
            continue
        for kind, pattern in [('title',rb'<sceneset\s+([^>]+)>'),('choice',rb'<sltadd\s+[^>]*,([^,>]+)>')]:
            for m in re.finditer(pattern, text, re.I):
                yield kind,[(i,*m.span(1))]
        body = re.sub(rb'<[^>]*>',b'',v).strip()
        if body and not body.isascii() and not body.startswith('【'.encode('cp932')):
            pos = text.index(body)
            check(lines[i][pos:pos+len(body)] == body, f'行 {i+1} 含内联指令')
            buf.append((i,pos,pos+len(body)))
        if b'<KW>' in v and buf:
            page += 1
            # 这两页中途切换了说话人。分别保存台词和旁白，保留游戏分页。
            cut = {(b'[E380A_TOP]',22):1, (b'[F090_H_TOP]',147):3}.get((lines[0],page))
            if cut:
                yield 'text',buf[:cut]
                yield 'text',buf[cut:]
            else:
                yield 'text',buf
            buf = []
    check(not buf,'对话末尾缺少等待指令')

def read_text(lines,loc):
    return '\n'.join(lines[i][a:b].decode('gbk') for i,a,b in loc)


def read_rows(path):
    """读取本仓库固定缩进、双引号标量的 YAML 子集。"""
    rows = []
    for no, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        match = re.fullmatch(r'(- |  )(id|type|speaker|ja|zh): (".*")',line)
        check(match, f'{path}:{no} 格式错误')
        prefix,key,value = match.groups()
        if key == 'id':
            rows.append({})
        check(rows and (prefix=='- ')==(key=='id') and key not in rows[-1], f'{path}:{no} 字段重复或缩进错误')
        rows[-1][key] = json.loads(value)
    return rows

def fit(lines, size, label):
    # 原包索引记录每个场景的字节位置。只增减独立注释，不挪动下一段。
    delta = len(NL.join(lines)) - size
    comments = [i for i,x in enumerate(lines) if x.startswith(b'//') and not any(t in x for t in (b'/*',b'*/'))]
    for i in sorted(comments, key=lambda k:len(lines[k]),reverse=delta>0):
        if not delta:
            break
        if delta>0:
            n = min(delta,len(lines[i])-2)
            if n:
                lines[i]=b'//'+b' '*(len(lines[i])-2-n)
            delta-=n
        else:
            n = min(-delta,max(0,128-len(lines[i])))
            lines[i]+=b' '*n
            delta+=n
    check(delta==0,f'{label} 剩余 {delta} 字节差额，请调整本场景译文长度')
    return NL.join(lines)

def rewrite(game, data, folder):
    buf = bytearray(data)
    found = set()
    changed = 0
    for label,lo,hi in scenes(game,data):
        found.add(label)
        rows = read_rows(folder/(label+'.yaml'))
        seg = data[lo:hi]
        lines = seg.split(NL)
        original = list(slots(seg))
        check(len(original)==len(rows),label+' 条目数量不符')
        edits = []
        for seq,((kind,loc),row) in enumerate(zip(original,rows),1):
            key = f'{label}-{seq:04d}'
            check(row.get('id')==key and row.get('ja'),key+' 缺原文或顺序错误')
            check(row.get('type') in (('dialogue','narration') if kind=='text' else (kind,)),key+' 类型不符')
            text = row.get('zh','')
            if text == read_text(lines,loc):
                continue
            parts = text.split('\n')
            check(len(parts)==len(loc),key+' 必须保留原来的换行数')
            for value,(i,a,b) in zip(parts,loc):
                check(value.strip() and value==value.strip(' \t') and not re.search(r'[\x00-\x1f<>]|//|/\*|\*/',value),key+' 有空行、控制字符、标签或注释')
                check(not value.startswith(('[','【')) and not (kind=='choice' and ',' in value),key+' 请使用全角标点或中文引号')
                try:
                    raw = value.encode('gbk')
                except UnicodeEncodeError as e:
                    raise ValueError(key+' 存在 GBK 不支持的字符') from e
                check(len(raw)<=max(b-a,56 if kind=='text' else 0),key+' 单行过长')
                edits.append((i,a,b,raw))
            changed+=1
        if not edits:
            continue
        for i,a,b,raw in sorted(edits,reverse=True):
            lines[i]=lines[i][:a]+raw+lines[i][b:]
        rebuilt = fit(lines,hi-lo,label)
        verified = [(kind,read_text(lines,loc)) for kind,loc in slots(rebuilt)]
        check(verified==[(kind,r['zh']) for (kind,_),r in zip(original,rows)],label+' 回读不符')
        buf[lo:hi] = rebuilt
    check(found=={p.stem for p in folder.glob('*.yaml')},game+' 译稿列表不符')
    print(f'{game} 共 {len(found)} 个场景，改动 {changed} 条')
    return bytes(buf)

def main():
    base = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/BASE
    check(hashlib.sha256(base.read_bytes()).hexdigest()==CHECKSUM,'请使用 Release 原始底包 '+BASE)
    with ZipFile(base) as z:
        entries = z.infolist()
        files = {entry.filename:z.read(entry) for entry in entries}
    for game,tag in [('A','Ａ'),('S','Ｓ')]:
        name = f'フォルト!!{tag}/msg.arc'
        files[name] = rewrite(game,files[name],ROOT/game/'剧情')
    out = ROOT/'发布'/'fault-sa-cn.zip'
    check(out.resolve()!=base.resolve(),'输出不能覆盖底包')
    out.parent.mkdir(exist_ok=True)
    with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=6) as z:
        # 保留发布包的文件顺序和时间戳，便于复核未改稿的重打结果。
        for entry in entries:
            z.writestr(entry, files[entry.filename], compress_type=ZIP_DEFLATED, compresslevel=6)
    with ZipFile(out) as z:
        check(z.testzip() is None and all(z.read(k)==v for k,v in files.items()),'ZIP 校验失败')
    print(out)

if __name__=='__main__':
    main()
