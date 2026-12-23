"""可选。提取日文版的菜单并用重绘的图片重新打包。"""
from pathlib import Path
import re, struct, hashlib, json, sys, shutil
from pac import unpack, repack
here=Path(__file__).resolve().parent
output=here.parent/'build'
root=output/'ui'
if len(sys.argv)!=3 or sys.argv[1] not in ('src','pack'):
    sys.exit('用法 python tools/menu.py src|pack "日文版目录"')
s=Path(sys.argv[2])
expected='7ee1852bf77c56a7dab51d361e94c6d2f2428958d39c7497d3a5fbfaffecb6fc'
if hashlib.sha256((s/'System.pac').read_bytes()).hexdigest()!=expected:
    sys.exit('请提供未经修改的日文版 System.pac')
from rebuild import records
songs=[r['zh'] for r in records(here.parent/'界面文字.yaml') if r['group']=='曲名']
assert len(songs)==56
def spm(b):
    assert b.startswith(b'SPM VER-2.00')
    m=struct.unpack_from('<I',b,13)[0]
    pos=17
    frames=[]
    for i in range(m):
        num=struct.unpack_from('<I',b,pos)[0]
        assert 0<=num<10
        for j in range(num):
            row=struct.unpack_from('<25i',b,pos+56*j)
            frames.append(row[11:22])
        pos+=44+56*num
    count=struct.unpack_from('<I',b,pos)[0]
    names=b[pos+4:].split(b'\0')[:count]
    return [[names[idx].decode('cp932').lower()[:-4],*rest] for idx,*rest in frames]
def source():
    data=unpack((s/'System.pac').read_bytes())
    p=root/'src'
    p.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(here/'标题.png',root/'标题.png')
    for n,b in data.items():
        if re.fullmatch('[a-z0-9_]+[.](png|spm|bmp)',n): (p/n).write_bytes(b)
    files={n:spm(data[n+'.spm']) for n in ['eventname','interface','bgmname','playbgmname']}
    files['songs']=songs[:55]
    (root/'table.json').write_text(json.dumps(files,ensure_ascii=False),'utf8')
if __name__=='__main__' and 'src' in sys.argv:source()
def pack():
    file='System.pac'
    raw=(s/file).read_bytes()
    hashb=lambda v:hashlib.sha256(v).hexdigest()
    assert hashb(raw)==expected
    old=unpack(raw)
    labels=json.loads((root/'manifest.json').read_text('utf8'))
    assert all(re.fullmatch('[a-z0-9_]+',k) for k in labels)
    changes={k+'.png':(root/'new'/(k+'.png')).read_bytes() for k in labels}
    assert len(changes)>=261 and all('titlemenu_'+str(i) in labels for i in range(16))
    assert len(labels['eventname'])==187 and len(labels['voicebutton'])==154
    assert len(labels['bgmname'])==len(labels['playbgmname'])==55
    assert sum(bool(re.fullmatch('kakeai[0-9]{3}',n)) for n in labels)==130
    assert sum(bool(re.fullmatch('movie[0-9]{2}',n)) for n in labels)==33
    assert sum(bool(re.fullmatch('future_[0-9]{2}(_1)?',n)) for n in labels)==37
    assert all(v[5]>=.65 for a in labels.values() for v in a)
    for k,v in changes.items():
        assert v[:24]==old[k][:24] and v.startswith(b'\x89PNG') and v!=old[k],k
    for k in ['eventname','bgmname','playbgmname']:
        for entry,record in zip(spm(old[k+'.spm']),labels[k]):
            x,y,r,d=entry[7:]
            t,cx,cy,sz,width,ratio=record
            assert x+2<=cx-width/2 and r-2>=cx+width/2 and y+2<=cy-sz/2 and d-2>=cy+sz/2,t
    new=repack(raw,changes)
    now=unpack(new)
    assert list(now)==list(old) and now==old|changes
    dst=output/file
    assert dst.resolve().parent==(output).resolve() and (not dst.exists() or dst.stat().st_nlink==1)
    dst.write_bytes(new)
    assert dst.read_bytes()==new
    stats={'原始System.pac':hashb(raw),file:hashb(new),'总资源数':len(old),'等尺寸替换PNG':len(changes),'未改资源数':len(old)-len(changes),'剧情回顾标题':187,'音乐曲名':55,'角色小剧场':130,'影片缩略图标题':33,'路线图按钮':37,'角色语音开关':77}
    print(stats)
    stats['资源摘要']={k:hashb(v) for k,v in changes.items()}
    (output/'界面图核验.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__' and 'pack' in sys.argv:pack()
