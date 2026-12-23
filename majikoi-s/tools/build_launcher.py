"""可选。用 Windows 自带的 .NET Framework 编译器和日文版的图标重新生成中文入口。"""
import os, struct, sys, subprocess
from pathlib import Path
import tempfile

def get_icon(game):
    # 读取给定原版程序的图标组，保留原来每一种分辨率。
    b=game.read_bytes()
    u16=lambda p:struct.unpack_from('<H',b,p)[0]
    u32=lambda p:struct.unpack_from('<I',b,p)[0]
    pe=u32(60)
    assert b[pe:pe+4]==b'PE\0\0' and u16(pe+24)==267
    first=pe+24+u16(pe+20)
    dirs=[first+40*i for i in range(u16(pe+6))]
    sec=next(p for p in dirs if b[p:p+5]==b'.rsrc')
    start=u32(sec+20)
    def entries(address):
        p=start+address
        return {u32(k):u32(k+4)&0x7fffffff for k in range(p+16,p+16+8*(u16(p+12)+u16(p+14)),8)}
    def chunk(addr):
        data=start+next(iter(entries(addr).values()))
        rva=u32(data)
        length=u32(data+4)
        owner=next(p for p in dirs if u32(p+12)<=rva and rva+length<=u32(p+12)+u32(p+16))
        base=u32(owner+20)+rva-u32(owner+12)
        assert length and base>=0 and base+length<=len(b)
        return b[base:base+length]
    blocks=entries(0)
    icons=entries(blocks[3]);groups=entries(blocks[14])
    group=chunk(next(iter(groups.values())))
    zero,t,count=struct.unpack_from('<HHH',group)
    assert zero==0 and t==1 and count and len(group)==6+14*count
    header=bytearray(group[:6]);content=bytearray()
    for i in range(count):
        p=6+i*14
        size,index=struct.unpack_from('<IH',group,p+8)
        data=chunk(icons[index])
        assert len(data)==size
        header+=group[p:p+12]+struct.pack('<I',6+count*16+len(content))
        content+=data
    return bytes(header+content)


if __name__ == '__main__':
    if len(sys.argv)!=2:
        sys.exit('用法 python tools/build_launcher.py "游戏目录"')
    game=Path(sys.argv[1])/'まじこいＳ.exe'
    here=Path(__file__).resolve().parent
    dest=here.parent/'build'
    dest.mkdir(exist_ok=True)
    target=dest/'MajikoiS_CN.exe'
    csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework/v4.0.30319/csc.exe'
    with tempfile.TemporaryDirectory(dir=dest) as work:
        icon=Path(work)/'game.ico'
        icon.write_bytes(get_icon(game))
        subprocess.run([str(csc),'/nologo','/codepage:65001','/platform:anycpu','/target:winexe',
                        '/optimize+','/debug-','/r:System.Windows.Forms.dll','/win32icon:'+str(icon),
                        '/out:'+str(target),'S启动器.cs','S窗口汉化.cs'],check=True,cwd=here,
                       env=dict(os.environ,TMP=work,TEMP=work))
        assert get_icon(target)==icon.read_bytes()
    print(target)
