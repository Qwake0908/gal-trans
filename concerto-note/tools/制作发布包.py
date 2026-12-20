"""在 Windows 上运行 python -B tools/制作发布包.py。使用系统已有的 .NET Framework 编译器。"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import os
import subprocess
import shutil

from 打包 import ROOT, build

NAME = "协奏曲笔记-简体中文补丁"
EXE = "concerto_cn.exe"
README = "使用说明.txt"


def main():
    csc = Path(os.environ['SystemRoot']) / 'Microsoft.NET' / 'Framework' / 'v4.0.30319' / 'csc.exe'
    if not csc.is_file():
        raise SystemExit(f'未找到系统的 .NET Framework 编译器 {csc}')
    xp3 = build()
    if xp3 is None:
        raise SystemExit('没有可发布的译稿')
    payload = xp3.read_bytes()
    digest = sha256(payload).hexdigest().upper()
    dest = ROOT.parent / '发布' / NAME
    dest.mkdir(exist_ok=True, parents=True)
    archive = dest.with_suffix('.zip')
    with TemporaryDirectory(dir=ROOT.parent / '发布') as temp:
        work = Path(temp)
        (work / 'payload.cs').write_text(
            'internal static class Payload { '
            f'public const int Length = {len(payload)}; public const string Hash = "{digest}";'
            ' }\n', encoding='ascii')
        subprocess.run([str(csc), '/nologo', '/target:winexe', '/platform:anycpu', '/optimize+',
                        '/debug-', '/codepage:65001', '/reference:System.Windows.Forms.dll',
                        f'/win32icon:{ROOT / "concerto.ico"}',
                        f'/resource:{xp3},cn.xp3', f'/out:{EXE}', str(ROOT / '启动器.cs'), 'payload.cs'],
                       check=True, cwd=work, env={**os.environ, 'TEMP':temp, 'TMP':temp})
        doc = (ROOT / README).read_text('utf-8-sig').replace('{sha256}', digest)
        (work / README).write_bytes(doc.replace('\n', '\r\n').encode('utf-8-sig'))
        if (work / EXE).read_bytes().count(payload) != 1:
            raise ValueError("启动器内嵌的补丁数据与译稿包不符")
        with ZipFile(work / archive.name, 'w', compression=ZIP_DEFLATED, compresslevel=9) as bundle:
            for name in (EXE, README):
                bundle.write(work / name, name)
        with ZipFile(work / archive.name) as bundle:
            for name in (EXE, README):
                if bundle.read(name) != (work / name).read_bytes():
                    raise ValueError(f'压缩包内的 {name} 不符')
                shutil.copyfile(work / name, dest / name)
        shutil.copyfile(work / archive.name, archive)
    print('中文数据包 SHA-256', digest)
    print('发布目录', dest)
    print('分享用压缩包', archive)


if __name__ == '__main__':
    main()
