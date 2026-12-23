"""从日中稿重建《认真和我谈恋爱！S》完整覆盖包。Python 3.10+，仅用标准库。"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import zipfile

from pac import dat, repack, segments, unpack
from S断行 import arrange

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = 'b0f03983526ca7966f018fa36820a2198c6b9d1ac581e04f7065b59297e0223b'
STRUCTURE = '2deeb4c3e600fab9499a963616088cefbe36a7a01270784ddbf2e403dbeb43f3'


def records(path):
    """仓库约定的 YAML 子集。每个值占一行，字符串使用 JSON 双引号。"""
    row = {}
    for i, line in enumerate(path.read_text('utf-8-sig').splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.startswith('- '):
            if row:
                yield row
            row = {}
        elif not row or not line.startswith('  '):
            raise ValueError(f'{path}:{i} 缩进有误')
        key, sep, value = line[2:].partition(': ')
        if not sep or not key.isidentifier() or key in row:
            raise ValueError(f'{path}:{i} 字段有误或重复')
        try:
            row[key] = json.loads(value)
        except ValueError as err:
            raise ValueError(f'{path}:{i} 请检查双引号和转义符') from err
    if row:
        yield row


def signature(story, ui, mapping):
    # 固定脚本定位、日文、资源名、控制符、姓名分隔符及跨条引号的方向。
    check = hashlib.sha256()
    for r in story + ui:
        info = dict(r)
        text = r['zh']
        if not isinstance(text, str) or not text.strip() or re.search(r'[\x00-\x1f\ufffd]', text):
            raise ValueError(f"空译文或不可见字符 {r.get('id', r.get('file'))}")
        if r.get('type') != '其他':
            tokens = re.findall(r'@(?:[vh][A-Za-z0-9_]+|[stwm]\d+|[kn])', text)
            info['zh'] = [tokens, text.count('@'), text.count('「') - text.count('」')]
        check.update(json.dumps(info, sort_keys=True, ensure_ascii=False).encode())
    check.update(json.dumps(mapping, sort_keys=True).encode())
    return check.hexdigest()


def read_project():
    files = sorted((ROOT/'分章').glob('*/*.yaml'))
    story = []
    for path in files:
        for r in records(path):
            if r['script'] != path.stem + '.bin':
                raise ValueError(f'脚本名不匹配 {path}')
            story.append(r)
    story.sort(key=lambda r: r['id'])
    ui = list(records(ROOT/'界面文字.yaml'))
    mapping = json.loads((ROOT/'游戏字表.json').read_text('utf-8-sig'))
    if len(files) != 258 or signature(story, ui, mapping) != STRUCTURE:
        raise ValueError('只修改可译行的 zh，保留指令、跨句引号、姓名分隔符、资源名和字表。请检查修改记录。')
    return story, ui, mapping


def encode(text, mapping, where):
    missing = set(text).difference(mapping)
    if missing:
        raise ValueError(f"{where} 字表未收录 {''.join(sorted(missing))!r}，请换字或同步扩展字体和字表")
    return ''.join(mapping[c] for c in text).encode('cp932')


def verified_repack(raw, contents, edits):
    # 保留未变化项的原始压缩流，回读时同时比较文件顺序、内容和未动的部分。
    delta = {k: v for k, v in edits.items() if v != contents[k]}
    packed = repack(raw, delta) if delta else raw
    result = unpack(packed)
    if list(result) != list(contents) or result != (contents | edits):
        raise ValueError('PAC 回读不一致')
    print(f'回读 {len(result)} 项，更新 {len(delta)} 项')
    return packed


def script(raw, story, mapping):
    content = unpack(raw)
    layout, report = arrange([(r['id'], None, None, None, r['type'], None, None, None, r['zh'])
                              for r in story])
    print('剧情排版', report)
    changes = defaultdict(dict)
    for r in story:
        if r['type'] == '其他':
            continue
        num = r['id']
        changes[r['script']][r['patch_index']] = encode(layout.get(num, r['zh']), mapping, num)
    edits = {}
    for name, patch in changes.items():
        prefix, strings, tail = segments(content[name])
        for idx, data in patch.items():
            if not strings[idx] or not data or b'\0' in data:
                raise ValueError(f'{name} 索引 {idx} 指向空项或包含空字符')
            strings[idx] = data
        edits[name] = prefix + b''.join(v+b'\0' for v in strings) + tail
        if segments(edits[name]) != (prefix, strings, tail):
            raise ValueError(f'{name} 指令段、字符串或尾部不一致')
    return verified_repack(raw, content, edits)


def config(raw, ui, mapping):
    content = unpack(raw)
    changes = defaultdict(dict)
    for r in ui:
        key = (r['row'], r['col'])
        changes[r['file']][key] = encode(r['zh'], mapping, (r['file'], key))
    edits = {}
    for name, patch in changes.items():
        work = bytearray(content[name])
        rows = dat(work)
        for (i, j), data in sorted(patch.items(), reverse=True):
            start, end, value = rows[i][j]
            if not isinstance(value, str):
                raise ValueError(f'{name} 字段类型错误')
            work[start:end] = data
        edits[name] = bytes(work)
        for i, row in enumerate(dat(edits[name])):
            for j, (_, _, value) in enumerate(row):
                old = rows[i][j][2]
                expected = patch[i, j].decode('cp932') if (i, j) in patch else old
                if value != expected:
                    raise ValueError(f'{name} 第 {i} 行第 {j} 列回读失败')
    return verified_repack(raw, content, edits)


def main():
    if not __debug__:
        raise SystemExit('请关闭 Python 的 -O 优化选项，以便执行校验')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('template', type=Path, help='v1.0 的完整 ZIP')
    parser.add_argument('--menu', action='store_true', help='使用 build/System.pac')
    parser.add_argument('--launcher', action='store_true', help='使用 build/MajikoiS_CN.exe')
    args = parser.parse_args()
    if hashlib.sha256(args.template.read_bytes()).hexdigest() != TEMPLATE:
        raise SystemExit('需要未修改的 majikoi-s-cn-v1.0.zip，请核对 SHA-256')
    out = ROOT/'build'/'majikoi-s-cn-rebuilt.zip'
    if out.resolve() == args.template.resolve() or out.is_symlink():
        raise SystemExit('请把输入 ZIP 放在输出路径以外')
    story, ui, mapping = read_project()
    with zipfile.ZipFile(args.template) as z:
        files = {name: z.read(name) for name in z.namelist()}
    files['Update2.pac'] = script(files['Update2.pac'], story, mapping)
    files['Config.pac'] = config(files['Config.pac'], ui, mapping)
    if args.menu:
        files['System.pac'] = (out.parent/'System.pac').read_bytes()
    if args.launcher:
        files['MajikoiS_CN.exe'] = (out.parent/'MajikoiS_CN.exe').read_bytes()
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, data in files.items():
            z.writestr(name, data)
    with zipfile.ZipFile(out) as z:
        if z.namelist() != list(files) or any(z.read(k) != v for k, v in files.items()):
            raise ValueError('成品 ZIP 回读失败')
    print(out)


if __name__ == '__main__':
    main()
