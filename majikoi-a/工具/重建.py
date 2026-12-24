"""在 2016 年日文合集和本版 ZIP 的基础上，从 YAML 重建五个分卷及合集。"""
from pathlib import Path
import argparse,json,os,subprocess,zipfile,sys,hashlib
from pac4 import archive
from 读取 import Pac,split,rows,VOICE,CONTROL,icon_from_exe
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
VOLS=range(1,6)
def config_name(v):return 'まじこいＡ－'+chr(0xff10+v)+'.pac'
def check(p,expected):
    actual=Pac(p)
    assert set(expected)==set(actual.index)
    for k,b in expected.items():assert actual.load(k)==b,k

def script(v,src,old,out,enc,dec):
    jp=Pac(src/f'Script{v}.pac')
    payload={}
    count=0
    for f in sorted((ROOT/'译稿'/f'A-{v}').glob('*.yaml')):
        name=f.stem+'.bin'
        head,j,tail=split(jp.load(name))
        prev,cn,end=split(old.load(name))
        assert (head,tail,len(j))==(prev,end,len(cn)),name
        rows_by_index={}
        for r in rows(f):
            idx=r['index']
            assert 0<=idx<len(j) and idx not in rows_by_index,(f,idx)
            rows_by_index[idx]=r
        for i,r in rows_by_index.items():
            z=r['zh']
            msg=(f.name,r['id'])
            assert j[i].decode('cp932')==r['ja'],msg
            assert z.strip() and not any(c in z for c in '\n\r\0'),msg
            assert VOICE.findall(z)==VOICE.findall(r['ja']),msg
            assert CONTROL.findall(z)==CONTROL.findall(cn[i].decode('cp932').translate(dec)),msg
            if 'name_index' in r:
                a=rows_by_index[r['name_index']]
                assert (a['ja'],a['zh'])==(r['speaker_ja'],r['speaker_zh']),msg
            if 'continues' in r:assert rows_by_index[r['continues']]['zh'].endswith('@k'),msg
            try:
                b=z.translate(enc).encode('cp932')
            except UnicodeEncodeError as e:
                raise ValueError(f'{msg} 有字符缺少映射：{e.object[e.start:e.end]}') from e
            assert b.decode('cp932').translate(dec)==z,msg
            j[i]=b
            count+=1
        payload[name]=head+b''.join(t+b'\0' for t in j)+tail
    assert set(payload)==set(old.index)==set(jp.index)-{'__global.bin'}
    archive(payload,out)
    check(out,payload)
    return count

def compile_entry(v,src,tmp,dst):
    cs=tmp/f'A{v}.cs'
    ico=tmp/f'A{v}.ico'
    ico.write_bytes(icon_from_exe((src/config_name(v)).with_suffix('.exe')))
    cs.write_text((ROOT/'工具/MajikoiA.cs.in').read_text('utf-8-sig').replace('@VOL@',str(v)),encoding='utf-8-sig')
    compiler=Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework/v4.0.30319/csc.exe'
    subprocess.run([str(compiler),'/nologo','/target:winexe','/platform:anycpu','/optimize+','/debug-',
        '/codepage:65001','/r:System.Windows.Forms.dll','/out:'+str(dst),'/win32icon:'+str(ico),str(cs)],
        cwd=tmp,env=dict(os.environ,TMP=str(tmp),TEMP=str(tmp)),check=True)
    assert icon_from_exe(dst)==ico.read_bytes()

def main():
    if not __debug__:raise RuntimeError('请勿使用 -O')
    parser=argparse.ArgumentParser()
    parser.add_argument('original',type=Path,help='未覆盖补丁的日文合集目录')
    parser.add_argument('bundle',type=Path,help='本项目 v1.0 合集 ZIP')
    parser.add_argument('output',type=Path,help='不存在的新目录')
    parser.add_argument('--ui',action='store_true',help='用 Node.js 重新排版图片')
    parser.add_argument('--launcher',action='store_true',help='用 .NET Framework 重新编译启动器')
    args=parser.parse_args()
    src=args.original.resolve()
    dest=args.output.resolve()
    assert not dest.exists() and not dest.is_relative_to(src),'请指定游戏目录外不存在的输出路径'
    assert hashlib.sha256(args.bundle.read_bytes()).hexdigest()=='216e4480312812f3f3e437d06e4ce0e1eea578773796a74807ad517a7413056e','请输入原始 v1.0 合集补丁'
    hashes=json.loads((ROOT/'工具/原版校验.json').read_text('utf8'))
    for n,d in hashes.items():assert hashlib.sha256((src/n).read_bytes()).hexdigest()==d,n
    tmp=dest/'中间文件'
    tmp.mkdir(parents=True)
    stage=dest/'覆盖文件'
    stage.mkdir()
    with zipfile.ZipFile(args.bundle) as z:
        for n in z.namelist():
            assert Path(n).name==n
            (stage/n).write_bytes(z.read(n))
    from 界面 import 数据 as ui
    ui.init(src)
    cfg=json.loads((stage/'uif_config.json').read_text('utf-8-sig'))['character_substitution']
    a,b=cfg['source_characters'],cfg['target_characters']
    enc,dec=str.maketrans(b,a),str.maketrans(a,b)
    common={'winmm.ini','winmm.dll','LoaderDll_x86.dll','LocaleEmulatorPlus_x86.dll','uif_config.json','Update.pac'}
    if args.ui:
        system=Pac(src/'System.pac')
        originals=tmp/'tmp/ui'
        originals.mkdir(parents=True)
        for k in system.index:
            if k.endswith('.png'):(originals/k).write_bytes(system.load(k))
        (tmp/'曲名.json').write_text(json.dumps(ui.songs,ensure_ascii=False),'utf8')
        subprocess.run(['node',str(ROOT/'界面/draw.cjs')],cwd=tmp,check=True)
        images={p.name:p.read_bytes() for p in (tmp/'界面/中文').glob('*.png')}
        assert set(images)==set(Pac(stage/'Update.pac').index)
        for k,img in images.items():assert img[:24]==system.load(k)[:24],k
        archive(images,stage/'Update.pac')
        check(stage/'Update.pac',images)
    def bundle(name,files):
        with zipfile.ZipFile(dest/name,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for n in sorted(files):z.write(stage/n,n)
        with zipfile.ZipFile(dest/name) as z:
            assert set(z.namelist())==set(files)
            for n in files:assert z.read(n)==(stage/n).read_bytes()
    total=0
    for v in VOLS:
        cn=config_name(v)
        sc=f'Update{v}.pac'
        exe=f'MajikoiA-{v}.exe'
        count=script(v,src,Pac(stage/sc),stage/sc,enc,dec)
        assert count==[21418,20209,18711,15662,24657][v-1]
        total+=count
        payload,_=ui.config(Pac(src/cn),enc,dec)
        archive(payload,stage/cn)
        check(stage/cn,payload)
        if args.launcher:compile_entry(v,src,tmp,stage/exe)
        doc=tmp/f'A-{v}-汉化说明.txt'
        doc.write_text(f'本包适用于日文合集 A-{v}，请先备份存档及同名文件，将全部内容解压覆盖至 System.pac 所在目录。双击 {exe} 启动。\n共用 Update.pac、三份 DLL、winmm.ini 和 uif_config.json。卸载时移出新增文件并还原备份，保留其他卷使用的共用文件。\n','utf-8-sig')
        with zipfile.ZipFile(dest/f'MajikoiA-{v}-CHS.zip','x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for n in sorted(common|{cn,sc,exe}):z.write(stage/n,n)
            z.write(doc,doc.name)
        with zipfile.ZipFile(dest/f'MajikoiA-{v}-CHS.zip') as z:assert not z.testzip() and len(z.namelist())==10
        print(f'A-{v} {count} 条',flush=True)
    assert total==100657
    bundle('MajikoiA-1-5-CHS.zip',[p.name for p in stage.iterdir()])
    print('已写入',dest)
if __name__=='__main__':main()
