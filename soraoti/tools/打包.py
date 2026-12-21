"""《坠入仰望的天空》v2.1 日版直装中文补丁回填。Python 3.10+，只用标准库。"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
BASE = "soraoti-cn-v2.1.zip"
PATCH = "patch2.xp3"
LAUNCHER = "soraoti_cn.exe"
MANIFEST = "soraoti.exe.manifest"
SHA = "2d0d6d77740609f77e0aa0aae0a622c969f97d138b0ef70fa5fecebc5a9874b2"
LAUNCHER_SHA = "9ec64a9d8619b9044f6a36d4595ff6901045cb68e0452731257e63ce6ff47e08"
MANIFEST_SHA = "872dca09e1d4ea4e39ecda8d92984baf2d3e55fb1f8168010c522c2cb71e6c1a"
INDEX_SHA = "07f118599627d8fd4c5e0342a8546a3eeee7941a8a5021ece3fa52cd16d70329"
MAGIC = b"XP3\r\n \n\x1a\x8bg\x01"
INLINE = re.compile(r"\[[^\[\]\n]+\]|\n")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def template(path):
    check(path.suffix.lower() == ".zip", f"请使用完整的 {BASE} 作为模板。")
    with zipfile.ZipFile(path) as archive:
        names = [PATCH, LAUNCHER, MANIFEST, "使用说明.txt"]
        check(archive.namelist() == names and archive.testzip() is None,
              f"压缩包内容不符，请重新下载完整的 {BASE}。")
        files = {name: archive.read(name) for name in names}
    check(len(files[PATCH]) == 1209948 and sha(files[PATCH]) == SHA,
          "补丁模板校验失败，请重新下载完整直装包。")
    check(sha(files[LAUNCHER]) == LAUNCHER_SHA and sha(files[MANIFEST]) == MANIFEST_SHA,
          "启动程序或编码设置校验失败，请重新下载完整直装包。")
    return files


def chunks(data):
    pos = 0
    while pos < len(data):
        key, length = struct.unpack_from("<4sQ", data, pos)
        pos += 12
        check(pos + length <= len(data), "XP3 索引长度有误。")
        yield key, data[pos:pos + length]
        pos += length


def unpack(data):
    """仅读取本补丁的单段压缩脚本，在内存中处理。"""
    offset, = struct.unpack_from("<Q", data, 11)
    mode, stored, size = struct.unpack_from("<BQQ", data, offset)
    check(data[:11] == MAGIC and mode == 1 and offset + 17 + stored == len(data), "XP3 头有误。")
    directory = zlib.decompress(data[offset + 17:])
    check(len(directory) == size, "XP3 索引有误。")
    scripts = {}
    for key, body in chunks(directory):
        parts = dict(chunks(body))
        info = parts[b"info"]
        flags, size, stored, count = struct.unpack_from("<IQQH", info)
        name = info[22:].decode("utf-16-le")
        kind, pos, size2, stored2 = struct.unpack("<IQQQ", parts[b"segm"])
        check(key == b"File" and not flags and len(name) == count and name not in scripts
              and re.fullmatch(r"[\w.-]+\.(?:ks|tjs)", name) and kind == 1
              and (size, stored) == (size2, stored2) and pos + stored <= offset, f"{name} 索引有误。")
        raw = zlib.decompress(data[pos:pos + stored])
        check(len(raw) == size and raw.startswith(b"\xff\xfe") and
              parts[b"adlr"] == struct.pack("<I", zlib.adler32(raw)), f"{name} 内容有误。")
        scripts[name] = raw[2:].decode("utf-16-le").replace("\r\n", "\n").split("\n")
    check(len(scripts) == 120, "补丁脚本数量不符。")
    return scripts


def chunk(key, data):
    return struct.pack("<4sQ", key, len(data)) + data


def pack(scripts):
    buf = bytearray(MAGIC + bytes(8))
    rows = []
    for name in sorted(scripts, key=str.casefold):
        raw = b"\xff\xfe" + "\r\n".join(scripts[name]).encode("utf-16-le")
        compressed = zlib.compress(raw, 9)
        info = struct.pack("<IQQH", 0, len(raw), len(compressed), len(name)) + name.encode("utf-16-le")
        segm = struct.pack("<IQQQ", 1, len(buf), len(raw), len(compressed))
        checksum = struct.pack("<I", zlib.adler32(raw))
        rows.append(chunk(b"File", chunk(b"info", info) + chunk(b"segm", segm) + chunk(b"adlr", checksum)))
        buf.extend(compressed)
    struct.pack_into("<Q", buf, 11, len(buf))
    directory = b"".join(rows)
    encoded = zlib.compress(directory, 9)
    return bytes(buf) + struct.pack("<BQQ", 1, len(encoded), len(directory)) + encoded


def read_items(rel, expected):
    """只接受仓库使用的单行双引号 YAML 子集，各值按 JSON 字符串解析。"""
    rows = []
    for number, line in enumerate((ROOT / rel).read_text("utf-8-sig").split("\n"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        where = f"{rel} 第 {number} 行"
        m = re.fullmatch(r'(- |  )([a-z_]+): (".*") *', line)
        check(m and (m[1] == "- ") == (m[2] == "id"), f"{where}，请检查字段、缩进和双引号。")
        if m[2] == "id":
            rows.append({})
        check(rows and m[2] not in rows[-1], f"{where}，遇到重复字段或缺少 id。")
        try:
            rows[-1][m[2]] = json.loads(m[3])
        except ValueError:
            raise ValueError(f"{where}，引号或反斜杠转义有误。") from None
    frozen = [{k: v for k, v in row.items() if k != "zh"} for row in rows]
    meta = json.dumps(frozen, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    check(sha(meta) == expected, f"{rel} 的条目、顺序或固定字段发生了变化。请只改 zh。")
    for row in rows:
        value = row.get("zh", "")
        where = f"{rel} {row['id']}"
        check(value.strip(), f"{where} 缺少译文。")
        check(not re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f\ud800-\udfff\ufeff\u2028\u2029]", value),
              f"{where} 含有无效字符。")
    return rows


def safe_label(value, code):
    check(value.strip() and not re.search(r'[\[\]"\\\n]|^\s*[@*;&%]', value), f"{code} 含有引擎保留字符。")


def apply_story(lines, rows, labels):
    changes = 0
    for item in rows:
        code, new = item["id"], item["zh"]
        loc = [int(n) for n in item["line"].split("-")]
        start, end = loc[0] - 1, loc[-1]
        if item["type"] == "choice":
            safe_label(new, code)
            line = lines[start]
            m = re.search(r' txt="([^"]*)"', line)
            check(line.startswith("@exlink ") and m, f"{code} 选项定位失败。")
            lines[start] = line[:m.start(1)] + new + line[m.end(1):]
            changes += (new != m[1])
            continue
        if "speaker" in item:
            name = item["speaker"]
            display = labels[item.get("speaker_ja", name)]
            line = lines[start - 1]
            marker = ' t="' + name + '"'
            check(line.startswith("@nm ") and marker in line, f"{code} 姓名牌定位失败。")
            if display != name:
                # 保留原头像检索键和语音号。姓名牌不参与正文全局替换。
                key = '' if ' rt="' in line else ' rt="' + name + '"'
                lines[start - 1] = line.replace(marker, ' t="' + display + '"' + key, 1)
        original = "\n".join(lines[start:end])
        old = original.removesuffix("[np]")
        check(INLINE.findall(old) == INLINE.findall(new), f"{code} 行内指令或换行的数量、内容、顺序有误。")
        text = INLINE.sub("", new)
        check(text.strip() and not re.search(r"[\[\]]", text) and not re.search(r"^\s*[@*;]", new, re.M),
              f"{code} 请保留正文，避免嵌入脚本指令。")
        lines[start:end] = (new + original[len(old):]).split("\n")
        changes += (old != new)
    return changes


def apply_ui(scripts, records, mapping):
    # 一个译文可对应多处控件。同一行从右向左替换，避免长度变化影响下一处。
    edits = {}
    wish = "Wish"
    for item in records:
        code, new = item["id"], item["zh"]
        if code == "U118":
            safe_label(new, code)
            wish = new
            continue
        if code in ("U178", "U179"):
            check(new.endswith("{n}") and new.count("{n}") == 1, f"{code} 请保留末尾的存档编号 {{n}}。")
            new = new[:-3]
        parts = new.split("｜")
        slots = mapping[code]
        check(len(parts) == 1 + max(s[4] for s in slots), f"{code} 请保留原有的全角分隔符 ｜。")
        for file, line, a, b, part in slots:
            old = scripts[file][line - 1][a:b]
            val = parts[part]
            shortcuts = r"\(&[A-Z0-9]\)|\\tShift\+F\d+"
            check(re.findall(shortcuts, old) == re.findall(shortcuts, val)
                  and old.count("&") == val.count("&"), f"{code} 请保留快捷键。")
            safe_label(re.sub(shortcuts, "", val), code)
            if old == val:
                continue
            key = (file, line, a, b)
            check(key not in edits or edits[key] == val, f"{code} 与共用同一控件的另一条译文冲突。")
            edits[key] = val
    for (name, line, a, b), val in sorted(edits.items(), reverse=True):
        src = scripts[name][line - 1]
        scripts[name][line - 1] = src[:a] + val + src[b:]
    # 此路线在原补丁中沿用英文。改名时只改存档卡片显示，保留存档内的原始键。
    if wish != "Wish":
        lines = scripts["saveload.ks"]
        mark = "drawText(160, 45, str,"
        check(lines[198].count(mark) == 1, "找不到 Wish 的显示位置。")
        lines[198] = lines[198].replace(mark, f'if(str == "Wish") str = "{wish}"; ' + mark)
    return len(edits) + (wish != "Wish")


def build(path):
    data = (TOOLS / "索引.json").read_text("utf-8-sig")
    check(sha(data.encode()) == INDEX_SHA, "定位索引有变动，请恢复 tools/索引.json。")
    index = json.loads(data)
    expected = index["files"]
    paths = {p.relative_to(ROOT).as_posix() for sub in ("剧情", "界面")
             for p in (ROOT / sub).rglob("*.yaml")}
    check(paths == set(expected), "译稿文件缺失或多出文件 " + "、".join(sorted(paths ^ set(expected))))
    scripts = unpack(template(path)[PATCH])
    names = "界面/姓名牌.yaml"
    ui = "界面/界面文本.yaml"
    labels = {}
    for row in read_items(names, expected[names]):
        safe_label(row["zh"], row["id"])
        labels[row["ja"]] = row["zh"]
    total = changed = 0
    for rel, checksum in expected.items():
        if rel.startswith("剧情/"):
            rows = read_items(rel, checksum)
            name = Path(rel).stem + ".ks"
            changed += apply_story(scripts[name], rows, labels)
            total += len(rows)
    windows = apply_ui(scripts, read_items(ui, expected[ui]), index["ui"])
    check(total == 28146 and len(labels) == 39, "译稿条数不符。")
    result = pack(scripts)
    check(unpack(result) == scripts, "回读 XP3 失败。")
    print(f"已核对 {total:,} 条正文与选项、{len(labels)} 种姓名牌、{len(index['ui'])} 条界面记录。")
    print(f"译稿改动涉及 {changed} 条正文与选项、{windows} 处界面显示。")
    return result


def bundle(patch, launcher, manifest, notes):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        files = [(PATCH, patch), (LAUNCHER, launcher), (MANIFEST, manifest), ("使用说明.txt", notes)]
        for name, blob in files:
            info = zipfile.ZipInfo(name, (2026, 12, 22, 0, 0, 0))
            info.create_system = 0
            info.external_attr = 0x20
            archive.writestr(info, blob, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(stream) as check_zip:
        check(check_zip.namelist() == [name for name, _ in files] and check_zip.testzip() is None
              and all(check_zip.read(name) == blob for name, blob in files), "回读 ZIP 失败。")
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, nargs="?", default=ROOT / BASE,
                        help="完整日版直装压缩包的路径")
    parser.add_argument("--check", action="store_true", help="试打包并回读，不写文件")
    args = parser.parse_args()
    files = template(args.base)
    patch = build(args.base)
    notes = (TOOLS / "使用说明.txt").read_text("utf-8-sig")
    archive = bundle(patch, files[LAUNCHER], files[MANIFEST],
                     notes.replace("\n", "\r\n").encode("utf-8-sig"))
    print(f"{PATCH}  SHA-256  {sha(patch)}")
    if args.check:
        return
    target = ROOT / "发布" / BASE
    check(target.resolve() != args.base.resolve(), "输入和输出路径不能相同。")
    target.parent.mkdir(exist_ok=True)
    temp = target.with_suffix(".zip.tmp")
    temp.write_bytes(archive)
    temp.replace(target)
    print(f"已生成 {target}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, zipfile.BadZipFile, zlib.error, struct.error) as exc:
        sys.exit(f"打包失败，{exc}")
