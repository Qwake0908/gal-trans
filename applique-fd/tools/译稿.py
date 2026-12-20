"""读取本作日中稿，用日文和姓名栏复原 KAG 模板，检查编号、位置与原稿。"""
from pathlib import Path
from hashlib import sha256
import json
import re
import zipfile

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
UI = ROOT / '界面'
OUT = ROOT / '发布'
TEMPLATE = TOOLS / '模板.zip'
EXPECTED = '05e38885111db432551e8346cc4027cc2d992db3d7363ecfbdd59e0c51041f38'


def check(ok, *facts):
    if not ok:
        raise ValueError(' / '.join(map(str, facts)))


check(sha256(TEMPLATE.read_bytes()).hexdigest() == EXPECTED, '模板.zip 版本不符')
with zipfile.ZipFile(TEMPLATE) as archive:
    parts = {n: archive.read(n) for n in archive.namelist()}
index = json.loads(parts['index.json'])


def parse(path):
    """只接受本仓库的逐行 YAML，字符串和数组用 JSON 引号与转义。"""
    relative = path.relative_to(ROOT).as_posix()
    rows = []
    for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        where = f'{relative}:{number}'
        if line.startswith('- '):
            rows.append({})
        else:
            check(rows and line.startswith('  '), where, '条目缩进错误')
        key, sep, value = line[2:].partition(': ')
        check(sep and key not in rows[-1], where, '字段格式错误或重复')
        try:
            rows[-1][key] = json.loads(value)
        except json.JSONDecodeError as error:
            raise ValueError(f'{where} 请检查双引号和转义') from error
    for n, row in enumerate(rows, 1):
        fields = {'zh', 'zh_title'} if row.get('type') == 'node' else {'zh'}
        check(fields == (row.keys() & {'zh', 'zh_title'}), relative, n, '译文字段不完整')
        for key in fields:
            s = row[key]
            check(isinstance(s, str) and s.strip() and not re.search(r'[\0\r\ufffd]', s),
                  relative, row.get('id', n), key, '译文为空或字符有误')
    fixed = [{k: v for k, v in r.items() if k not in ('zh', 'zh_title')} for r in rows]
    raw = json.dumps(fixed, ensure_ascii=False, sort_keys=True).encode('utf-8')
    check(sha256(raw).hexdigest() == index['fixed'][relative], relative,
          '原文、编号、角色、顺序或其他固定字段发生变化')
    return rows


def scenario(name, rows, fingerprint):
    """将拆分前每一行的原文恢复到演出指令之间，再核对整份脚本。"""
    lines = [('【' + r['speaker'] + '】' if 'speaker' in r else '') + r['ja'] for r in rows]
    offsets = [0] * len(lines)

    def restore(m):
        i, size = map(int, m.groups())
        start = offsets[i]
        offsets[i] += size
        return lines[i][start:offsets[i]]

    template = parts['scenario/' + name].decode('utf-8')
    script = re.sub(r'<<J:(\d+):(\d+)>>', restore, template)
    check(offsets == list(map(len, lines)), name, '日文分段与模板不符')
    raw = script.replace('\n', '\r\n').encode('cp932')
    check(sha256(raw).hexdigest() == fingerprint, name, '原文与日文脚本不符')
    return script
