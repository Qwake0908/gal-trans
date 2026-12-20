"""CHANGE! v1.1 中文补丁的文本重打包工具。Python 3.10+，不运行游戏。"""
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent.parent
BASE = 'change-cn-v1.1.zip'
BASE_SHA = '3e57a60b13141f73e8431d33c48ca6cbb1206fb10766d6ed343ab7271e6475f1'
N = 24057
START = 0xb8000
EXE = 'CHANGE_CN.exe'
CONTROL = re.compile(r':NameSuffix|\((?:r|E|f=[24]|[cs]=\d+,\d+,\d+)\)')


def read_rows():
    rows = {}
    files = sorted((ROOT/'剧情').glob('*.yaml'))
    if len(files) != 200:
        raise ValueError(f'需要 200 个场景，实际找到 {len(files)} 个')
    for path in files:
        row = None
        for n, line in enumerate(path.read_text('utf-8-sig').splitlines(), 1):
            if not line.strip():
                continue
            loc = f'{path.name} 第 {n} 行'
            m = re.fullmatch(r'- id: (\d+)', line)
            if m:
                i = int(m[1])
                if i in rows or not 0 <= i < N:
                    raise ValueError(f'{loc}：编号 {i} 重复或越界')
                row = {'loc': f'{path.name} id {i}'}
                rows[i] = row
                continue
            m = re.fullmatch(r'  (speaker|ja|zh): (".*")', line)
            if row is None or not m or m[1] in row:
                raise ValueError(f'{loc}：字段格式不符或重复')
            try:
                row[m[1]] = json.loads(m[2])
            except ValueError as e:
                raise ValueError(f'{loc}：请检查双引号和转义') from e
    if len(rows) != N:
        raise ValueError(f'缺少编号 {sorted(set(range(N))-rows.keys())[:10]}')
    return rows


def display(i, name, text):
    # 沿用 v1.1 对旧稿特殊字符的处理。不要让引擎把网名当成变量。
    if name == 'Mi@Okita':
        name = 'Mi＠Okita'
    if i == 3469:
        text = text.replace('(m=这男人)', '')
    if i == 5155:
        text = text.replace('(f=)', '')
    return name, text


def encode(value, original, limit, loc):
    if CONTROL.findall(value) != CONTROL.findall(original.decode('gbk')):
        raise ValueError(f'{loc}：姓名变量或演出指令与底包不一致')
    if re.search(r"""[\x00-\x1f"'@_:()<>]""", CONTROL.sub('', value)):
        raise ValueError(f'{loc}：含引擎保留字符或未识别的命令')
    if re.search(r':NameSuffix(?!$|[\u0080-\uffff]|\()', value):
        raise ValueError(f'{loc}：姓名变量后紧跟了半角字符')
    try:
        data = value.encode('gbk')
    except UnicodeEncodeError as e:
        raise ValueError(f'{loc}：GBK 无法表示 {value[e.start:e.end]!r}') from e
    if len(data) > limit or bool(data) != bool(original):
        raise ValueError(f'{loc}：不能增删字段，当前 {len(data)} 字节，上限 {limit}')
    return data


def build_table(base, rows):
    """旧脚本校验值、原姓名、指令位置均保持不变，仅更新显示字段。"""
    buf = bytearray(16 + 4*(N+1))
    changed = 0
    for i in range(N):
        a, b = struct.unpack_from('<II', base, 16+4*i)
        record = base[a:b]
        old_len, name_len, text_len = record[5:8]
        p = 8 + old_len
        q = p + name_len
        if q+text_len != len(record):
            raise ValueError(f'底包第 {i} 条结构有误')
        row = rows[i]
        loc = row['loc']
        name, text = display(i, row.get('speaker',''), row.get('zh',''))
        if not text.strip():
            raise ValueError(f'{loc}：正文为空')
        speaker = encode(name, record[p:q], 31, loc + ' speaker')
        body = encode(text, record[q:], 255, loc + ' zh')
        new = record[:6] + bytes((len(speaker),len(body))) + record[8:p] + speaker + body
        changed += new != record
        struct.pack_into('<I', buf, 16+4*i, len(buf))
        buf.extend(new)
    struct.pack_into('<I', buf, 16+4*N, len(buf))
    struct.pack_into('<8sII', buf, 0, b'CHZH1\0\0\0', N, len(buf))
    print(f'共 {N} 条，相对 v1.1 修改了 {changed} 条。')
    return buf


def replace_table(exe, table):
    # 仅用于固定哈希的 v1.1。末尾 .cntext 为只读文本表，表长由
    # dialogue_cn.c 中的 PAYLOAD_SIZE 校验。两处编译期常量需与表长同步。
    header = bytearray(exe[:START])
    pe = struct.unpack_from('<I', header, 0x3c)[0]
    opt = pe + 24
    section = opt + struct.unpack_from('<H', header, pe+20)[0] + 4*40
    old_size, rva, raw_size, offset = struct.unpack_from('<4I', header, section+8)
    if header[section:section+8] != b'.cntext\0' or offset != START or START+raw_size != len(exe):
        raise ValueError('底包缺少预期的 .cntext 文本表')
    for pos in (0x81829, 0x8185c):
        if header[pos:pos+4] != struct.pack('<I', old_size):
            raise ValueError('底包的文本长度标记不一致')
        struct.pack_into('<I', header, pos, len(table))
    aligned = (len(table)+4095) & ~4095
    initialized = struct.unpack_from('<I', header, opt+8)[0]
    struct.pack_into('<I', header, opt+8, initialized + aligned - raw_size)
    struct.pack_into('<I', header, opt+56, rva + aligned)
    struct.pack_into('<III', header, section+8, len(table), rva, aligned)
    return bytes(header) + bytes(table).ljust(aligned, b'\0')


def main():
    if len(sys.argv)>2:
        raise ValueError('只需指定一个 v1.1 ZIP 的路径')
    src = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/BASE
    if not src.is_file():
        raise ValueError(f'请先从 Releases 下载 {BASE} 并放在 change 目录，或传入 ZIP 路径')
    data = src.read_bytes()
    if hashlib.sha256(data).hexdigest() != BASE_SHA:
        raise ValueError('请使用未经修改的 v1.1 中文补丁 ZIP，不要解压后重压')
    with ZipFile(io.BytesIO(data)) as z:
        files = {name:z.read(name) for name in z.namelist()}
    rows = read_rows()
    table = build_table(files[EXE][START:], rows)
    files[EXE] = replace_table(files[EXE], table)
    out = io.BytesIO()
    with ZipFile(out, 'w', ZIP_DEFLATED, compresslevel=9) as z:
        for name, content in files.items():
            z.writestr(name, content)
    with ZipFile(out) as z:
        if any(z.read(k) != v for k,v in files.items()):
            raise ValueError('生成文件回读失败')
    dest = ROOT/'发布'/'change-cn.zip'
    if src.resolve() == dest.resolve():
        raise ValueError('请把底包放在输出路径之外')
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes(out.getvalue())
    print('已生成',dest)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as e:
        sys.exit(str(e))
