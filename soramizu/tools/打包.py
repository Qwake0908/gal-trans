"""Python 3.10+，从日中对照稿和 v1.0 发布包重建中文程序。"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import re
import sys

BASE = Path(__file__).resolve().parents[1]
EXE = 'soramizu_cn.exe'
HASH = '68eb1fc402a80bfbb796d6003429a54b0f7b11801301d113aafd747d03072394'
START, END = 0x9e89d, 0x9d6970
EOL, SEP = b'\r\n', b'#\r\n'
TOP = re.compile(rb'\[([A-Za-z0-9_]+)_TOP\]')
CN = '【'.encode('gbk')
JP = '【'.encode('cp932')


def read_rows():
    # 仅读取仓库约定的 YAML 子集，所有值都使用 JSON 兼容双引号。
    rows = {}
    for path in [BASE/'选项.yaml', BASE/'场景标题.yaml', *sorted((BASE/'剧情').glob('*.yaml'))]:
        row = None
        for n, line in enumerate(path.read_text(encoding='utf-8-sig').split('\n'), 1):
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            m = re.fullmatch(r'(- |  )([a-z]+): (".*")\s*', line)
            if not m or (m[1] == '- ') != (m[2] == 'id'):
                raise ValueError(f'{path.name} 第 {n} 行格式有误')
            key, value = m[2], json.loads(m[3])
            if key == 'id':
                if value in rows:
                    raise ValueError(f'重复条目 {value}')
                row = rows[value] = {}
            if row is None or key in row:
                raise ValueError(f'{path.name} 第 {n} 行字段错误')
            row[key] = value
    return rows


def text_bytes(s, tag):
    if any(c in s for c in ('//', '/*', '*/', '<', '>', '#', '[', ']')) or re.search(r'[\x00-\x1f]', s):
        raise ValueError(f'{tag} 译文中含有控制字符或指令')
    try:
        return s.replace('♪', '^o^').encode('gbk')
    except UnicodeEncodeError as err:
        raise ValueError(f'{tag} 的「{s[err.start:err.end]}」不能编码为 GBK') from err


def replace_text(lines, idx, old, new, tag):
    if not old:
        if new:
            raise ValueError(f'{tag} 请保留原有空行')
        return
    if not new.strip() and old.strip('　 \t'.encode('gbk')):
        raise ValueError(f'{tag} 缺少译文')
    raw = text_bytes(new, tag)
    markers = lambda b: re.findall(rb'\{[^{}]*\}|[{}]', b)
    if markers(old) != markers(raw):
        raise ValueError(f'{tag} 占位符数量、内容或顺序有变')
    lines[idx] = lines[idx].replace(old, raw, 1)


def fit(lines, size, sc):
    """各脚本独立定长。只回收空行与行尾注释，不改变指令或跨脚本借空间。"""
    remain = size - sum(len(l)+2 for l in lines)
    if remain < 0 or remain in (1, 3):
        for i in reversed(range(len(lines))):
            line = lines[i]
            pos = line.find(b'//')
            if pos < 0 or b'/*' in line or b'*/' in line or line[:pos].endswith(b':'):
                continue
            lines[i] = line[:pos]
            remain += len(line)-pos
            if remain >= 0 and remain not in (1, 3):
                break
        for i in reversed(range(len(lines))):
            if remain >= 0 and remain not in (1, 3):
                break
            if lines[i] == b'':
                lines[i] = None
                remain += 2
    if remain < 0 or remain in (1, 3):
        raise ValueError(f'{sc} 无法等长回填，剩余 {remain} 字节，请缩短译文')
    result = EOL.join(l for l in lines if l is not None)+EOL
    if remain % 2:
        result += b'// '+EOL
        remain -= 5
    while remain >= 8:
        take = min(remain, 84)
        result += b'//' + b' '*(take-4) + EOL
        remain -= take
    result += EOL*(remain//2)
    if len(result) != size:
        raise ValueError(f'{sc} 脚本长度异常')
    return result


def build(data, rows):
    if hashlib.sha256(data).hexdigest() != HASH:
        raise ValueError('请使用 Release 中未经修改的 soramizu-cn-v1.0.zip')
    result = bytearray(data)
    cursor = START
    page = choice = title = 0
    for block in data[START:END].split(SEP)[:-1]:
        m, = TOP.finditer(block)
        sc = m[1].decode('ascii')
        raw = block[m.start():]
        cursor += m.start()
        lines = raw.split(EOL)[:-1]
        segments = []
        for i, line in enumerate(lines):
            t = line.partition(b'//')[0].strip()
            if not t or t.startswith((JP, CN)):
                continue
            if t.startswith(b'<SceneSet '):
                title += 1
                tag = f'T{title:03}'
                original = t[len(b'<SceneSet '):t.index(b'>')]
                zh = rows.pop(tag)['zh']
                if ',' in zh:
                    raise ValueError(f'{tag} 请用全角逗号')
                lines[i] = line.replace(t, b'<SceneSet '+text_bytes(zh, tag)+t[t.index(b'>'):], 1)
                if not original or not zh.strip():
                    raise ValueError(f'{tag} 标题不能为空')
            elif t.startswith(b'<SltAdd '):
                choice += 1
                tag = f'C{choice:03}'
                row = rows.pop(tag)
                a, target, old = t[:-1].split(b',', 2)
                if row['script'] != sc or row['target'] != target.decode('cp932'):
                    raise ValueError(f'{tag} 跳转标签有误')
                if ',' in row['zh'] or not row['zh'].strip():
                    raise ValueError(f'{tag} 选项不能为空或含半角逗号')
                lines[i] = line.replace(t, a+b','+target+b','+text_bytes(row['zh'], tag)+b'>', 1)
            elif b'<KW>' in t or t.endswith(b'<CR>'):
                body = t.split(b'<KW>')[0] if b'<KW>' in t else t[:-4]
                segments.append((i, body.removeprefix(b'/*')))
                if b'<KW>' not in t:
                    continue
                page += 1
                tag = f'{sc}-{page:05}'
                zh = rows.pop(tag)['zh']
                parts = zh.split('{AMOUNT}') if page in (12749, 12762) else zh.split('\n')
                if len(parts) != len(segments) or ('{AMOUNT}' in zh) != (page in (12749, 12762)):
                    raise ValueError(f'{tag} 请保留换行和金额标记')
                for (idx, old), new in zip(segments, parts):
                    replace_text(lines, idx, old, new, tag)
                segments.clear()
            elif page+1 in (1054, 12749, 12762, 43897) and t.startswith(('「'.encode('gbk'), '菜摘芽被举'.encode('gbk'))):
                segments.append((i, t))
        if segments:
            raise ValueError(f'{sc} 存在未结束的对话页')
        result[cursor:cursor+len(raw)] = fit(lines, len(raw), sc)
        cursor += len(raw)+len(SEP)
    if cursor != END or rows or (page, choice, title) != (57323, 578, 592):
        raise ValueError('条目总数或脚本边界异常')
    return bytes(result)


def main():
    source = Path(sys.argv[1]) if len(sys.argv)>1 else BASE/'soramizu-cn-v1.0.zip'
    with ZipFile(source) as z:
        exe = build(z.read(EXE), read_rows())
        note = z.read('使用说明.txt')
    out = BASE/'发布'/'soramizu-cn.zip'
    out.parent.mkdir(exist_ok=True)
    if out.resolve() == source.resolve():
        raise ValueError('输出路径与底包相同')
    with ZipFile(out, 'w', ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr(EXE, exe)
        z.writestr('使用说明.txt', note)
    print(out)
    print(EXE, hashlib.sha256(exe).hexdigest())


if __name__ == '__main__':
    main()
