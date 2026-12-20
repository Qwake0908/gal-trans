"""用当前译稿生成《黄昏的前方》简体中文补丁。用 --check 在编译前检查内容。"""
from pathlib import Path
import argparse
import collections
import csv
import hashlib
import json
import os
import re
import subprocess
import zipfile

from 译稿 import TOOLS, ROOT, OUT, UI, check, parse, parts, index, scenario
from 界面回填 import build_ui

LABEL=re.compile(r'【([^】]+)】')
FONT=re.compile(r'(\[font [^\]]+\])(.+?)(\[font size=default\])$')
FORBIDDEN=re.compile(r'[\x00-\x1f\x7f\u2028\u2029\[\]\\@【】]')


def chunks(s):
    block=[]
    for i,raw in enumerate(s.splitlines()+['']):
        line=raw.lstrip('\t')
        if line.startswith(';'):continue
        if line.startswith('[font '):
            line=re.sub(r'\[font [^\]]+\]','',line)
        if not line.strip() or line.startswith('*') or (line.startswith('[') and not re.match(r"\[[^\]' ]+'[^\]]+\]",line)):
            if len(block)==1 and re.fullmatch(r"【[^】]+】",block[0][1]) and not line.strip():continue
            if block:
                yield (block[0][0],block[-1][0],''.join(x for _,x in block),'body')
                block=[]
            if line.startswith('*') and '|' in line and line.split('|',1)[1]:
                yield (i,i,line.split('|',1)[1],'title')
            if line.startswith('[seladd ') and (m:=re.search('text="([^"]+)"',line)):
                yield (i,i,m.group(1),'choice')
            continue
        block.append((i,line))


def verify_caption(s,desc,lines=False):
    value=s.replace('\n','') if lines else s
    check(value and s.strip()==s and not FORBIDDEN.search(value),desc,'控制符或空文',repr(s))
    check(not re.search(r'[ぁ-ゖァ-ヺ]|TODO|待译|未翻译|翻译失败|待翻译|待校对|�',s),desc,'疑似漏译',s)


def original_marker(raw,name):
    m=LABEL.match(raw)
    if not m:return ''
    char,_,old=m[1].partition('/')
    return '【'+char+('/'+name if old or name!=char else '')+'】'


def wrap(lines,s):
    # KAG 在本作中将相邻非空行连读。保留源文件每一行，优先在标点处断行。
    if len(lines)==1:return [s]
    units=[len(t) for t in lines]
    check(len(s)>=len(lines),'文本过短',s,lines)
    cuts=[0]
    for ix in range(1,len(lines)):
        goal=sum(units[:ix])*len(s)/sum(units)
        lo=cuts[-1]+1
        hi=len(s)-(len(lines)-ix)
        def score(at):
            a,b=s[at-1:at],s[at:at+1]
            v=abs(at-goal)
            if b in '　 \t;*#@' or a in '　 \t': v+=1000
            if a in '「『《（“‘':v+=8
            if b in '，。？！、：；”’》」』）…—～':v+=5
            if a.isascii() and a.isalnum() and b.isascii() and b.isalnum():v+=6
            if a in '，。！？、；：」』）':v-=2
            return v
        cuts.append(min(range(lo,hi+1),key=score))
    cuts.append(len(s))
    result=[s[a:b] for a,b in zip(cuts,cuts[1:])]
    check(''.join(result)==s,'分行不一致')
    return result


def fill_body(lines,orig,a,b,raw,r,where):
    marker=original_marker(raw,r.get('name'))
    items=[]
    for i in range(a,b+1):
        x=orig[i].lstrip('\t')
        if not x.strip() or x.startswith(';'):continue
        start=orig[i][:len(orig[i])-len(x)]
        if i==a and marker:
            m=LABEL.match(x)
            check(m,where,'姓名栏丢失')
            start+=marker
            x=x[m.end():]
            if not x:
                lines[i]=start
                continue
        end=''
        if x.startswith('[font '):
            font=FONT.fullmatch(x)
            check(font,where,'字号格式',x)
            start+=font[1];x=font[2];end=font[3]
        items.append((i,start,x,end))
    check(items,where,'正文空')
    parts=wrap([item[2] for item in items],r['zh'])
    for (i,start,_,end),val in zip(items,parts):
        check(val.strip()==val and val and val[0] not in (';','*','@','[','#'),where,'非法行首或空白',val)
        lines[i]=start+val+end
    return marker+r['zh']


def skeleton(s):
    keep=[]
    for i,raw in enumerate(s.splitlines(),1):
        text=raw.lstrip('\t')
        if text.startswith('*') and '|' in text:text=text.partition('|')[0]+'|'
        if text.startswith('[seladd '):text=re.sub(r'text="[^"]+"','text=""',text)
        if text.startswith('[font '):text=FONT.sub(r'\1\3',text)
        if text.startswith(('【',)):
            text='【'+LABEL.match(text)[1].partition('/')[0]+'】'
        elif text.startswith('[') and re.match(r"\[[^\]' ]+'[^\]]+\]",text):continue
        elif text and not text.startswith((';','*','[','@')):continue
        keep.append((i,text))
    return keep


def pack_script(name, body, title, rows):
    n = Path(name).stem
    orig=body.split('\n');lines=orig[:]
    groups=list(chunks(body)); expect=[]
    check(len(groups)==len(rows),n,'原文与译稿行数不符')
    for (a,b,raw,k),r in zip(groups,rows):
        where=f"{n}:{a+1}"
        check(int(r['id']) == a+1, where, '编号与原文件不符')
        z=r['zh']
        verify_caption(z,where)
        if k=='title':
            check(z==title and '|' not in z,where,'和流程图标题不符',z,title)
            lines[a]=orig[a].partition('|')[0]+'|'+z
        elif k=='choice':
            check('"' not in z and len(z)<=23,where,'选项过宽或引号')
            lines[a]=orig[a].replace('text="'+raw+'"','text="'+z+'"',1)
        else:
            z=fill_body(lines,orig,a,b,raw,r,where)
        expect.append((a,b,z,k))
    dest='\n'.join(lines)
    check(skeleton(body)==skeleton(dest),n,'命令、角色、标签、注释或行号变化')
    check(len(lines)==len(orig),n,'行号有变化')
    encoded=dest.replace('\n','\r\n').encode('utf-16')
    test=encoded.decode('utf-16').replace('\r\n','\n')
    check(test==dest and encoded.startswith(b'\xff\xfe'),n,'编码不一致')
    readback=list(chunks(test))
    check(len(expect)==len(readback),n,'回读数变化',len(expect),len(readback))
    for first,second in zip(expect,readback):
        check(first==second,n,'回读内容变化',first,second)
    return encoded


def make_data():
    flow = parse(UI / '流程图.yaml')
    titles = {}
    for row in flow:
        key = row['id']
        verify_caption(row['zh'], key, True)
        if row['type'] != 'status':
            lines = row['zh'].split('\n')
            check(len(lines) == len(row['ja'].split('\n')) and
                  all(0 < len(s) <= 21 for s in lines), key, '简介行数或长度有误')
        if row['type'] == 'node':
            verify_caption(row['zh_title'], key, True)
            pair = row['zh_title'].split('\n')
            check(len(pair) == 2 and all(pair), key, '标题应为两行')
            titles[row['file']] = '／'.join(reversed(pair))
        elif key == 'prologue':
            titles['総合プロローグ.txt'] = row['zh']
    scripts = index['scenarios']
    expected = {ROOT / rel for _, rel, _ in scripts}
    check(len(titles) == len(scripts) == 107 and
          set((ROOT / '剧情').rglob('*.yaml')) == expected, '剧本文件数量或路径变动')
    docs, stats, table = {}, collections.Counter(), []
    for name, rel, fingerprint in scripts:
        rows = parse(ROOT / rel)
        body = scenario(name, rows, fingerprint)
        data = pack_script(name, body, titles[name], rows)
        docs[name] = data
        count = collections.Counter(r['type'] for r in rows)
        stats.update(count)
        table.append([rel, name, count['dialogue'], count['narration'], count['choice'],
                      hashlib.sha256(data).hexdigest()])
    check(stats == dict(dialogue=11394, narration=6595, choice=28, title=107), '总条目数不符')
    print(f"剧情 {len(docs)} 份，正文 {stats['dialogue'] + stats['narration']} 条，选项 {stats['choice']} 条")
    return docs, flow, table


def report(filename, header, rows):
    with (OUT / filename).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def plugin_text(flow):
    # 变量替换仅使用已核对 key 以及 JSON 转义后的中文字面量。
    template=(TOOLS/'流程图.tjs').read_text(encoding='utf-8-sig')
    def q(s):return json.dumps(s,ensure_ascii=False)
    lines=[];notices=[]
    for r in flow:
        key=r['id']
        if r['type']=='node':
            item='book.items['+q(key)+']'
            lines.extend([item+'.caption = '+q(r['zh_title'])+';',item+'.summary = '+q(r['zh'].split('\n'))+';'])
        elif r['type']=='overview':
            lines.append('book.summary['+str(r['page'])+'] = '+q(r['zh'].split('\n'))+';')
        elif key in ('locked','unfinished','empty','prologue'):
            template=template.replace('@'+key.upper()+'@',q(r['zh']))
        else:
            notices.append('if (msg == '+q(r['ja'])+') msg = '+q(r['zh'])+';')
    check(len(lines)==219 and len(notices)==4,'描述行数')
    template=template.replace('// @ROWS@','\n            '.join(lines)).replace('// @NOTICES@','\n                    '.join(notices))
    check(not re.search(r'@[A-Z]+@',template),'流程图占位符残留')
    return template


def assemble(docs,flow):
    ui,labels,log=build_ui()
    folders=index['folders']
    check(len(folders)==len(set(folders))==42 and "" in folders,'主包目录不完整')
    layout=(TOOLS/'资源目录.tjs').read_text('utf-8-sig').replace('@FOLDERS@',json.dumps(folders,ensure_ascii=False))
    code=labels+plugin_text(flow)
    payload={'runtime.xp3':parts['runtime.xp3'],
           'video/Storages.tjs':layout.encode('utf-16'),
           'TwilightCN/Language.tjs':code.encode('utf-16')}
    payload.update({'TwilightCN/'+n:data for n,data in docs.items()})
    payload.update({'TwilightCN/Interface/'+n:data for n,data in ui.items()})
    check(len(payload)==len(set(k.lower() for k in payload)), '同名资源')
    check(len(log)==680 and len(payload)==137, '界面或资源数量异常')
    report('界面核对.csv', ['条目','原位置','类别','实际落点','显示文字'], log)
    return payload


def build_labels():
    # 菜单直接使用界面稿。游戏的原生控件另需日文与显示名的查找表。
    native, menus = [], []
    quote = lambda s: json.dumps(s, ensure_ascii=False)
    for filename in ('界面文本.yaml', '立绘鉴赏.yaml'):
        for row in parse(UI / filename):
            ja, zh = row['ja'], row['zh']
            pair = '{' + quote(ja) + ', ' + quote(zh) + '}'
            if row['source'] == '启动器.cs':
                check('\n' not in zh and ja.count('\t') == zh.count('\t'), row['id'], '菜单格式')
                menus.append('            ' + pair + ',')
            elif '$' not in zh and len(zh) <= 72:
                native.append('new string[]' + pair)
    code = (TOOLS / '启动器.cs').read_text('utf-8-sig')
    mark = '            // @WINDOW_MENU@'
    check(len(menus) == 79 and code.count(mark) == 1, '窗口菜单不完整')
    launcher = OUT / '启动器.cs'
    launcher.write_text(code.replace(mark, '\n'.join(menus)), encoding='utf-8-sig')
    labels = OUT / 'NativeLabels.cs'
    labels.write_text('namespace TwilightCN {internal static class NativeLabels {'
                      'internal static readonly string[][] Rows=new string[][]{\n' +
                      ',\n'.join(native) + '};}}\n', encoding='utf-8-sig')
    return launcher, labels


def data_archive(payload):
    target = OUT / 'twilight.zip'
    with zipfile.ZipFile(target, 'w') as z:
        for name, raw in payload.items():
            info = zipfile.ZipInfo(name, (2026, 12, 21, 0, 0, 0))
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        check(z.testzip() is None and z.namelist() == list(payload) and
              all(z.read(k) == v for k, v in payload.items()), '压缩回读失败')
    print('中文数据包 SHA-256', hashlib.sha256(target.read_bytes()).hexdigest())
    return target


def release(packed, launcher, labels):
    csc = Path(os.environ.get('WINDIR', '')) / 'Microsoft.NET/Framework/v4.0.30319/csc.exe'
    check(csc.is_file(), '完整打包需要 Windows 自带的 .NET Framework 4 编译器。仅检查请加 --check')
    exe = OUT / 'appliquefd_cn.exe'
    cmd = [csc, '/nologo', '/target:winexe', '/optimize+', '/platform:anycpu', '/codepage:65001',
           '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll',
           '/reference:System.IO.Compression.dll', '/out:' + str(exe),
           '/win32icon:' + str(TOOLS / 'appliquefd.ico'),
           '/resource:' + str(packed) + ',Twilight.modding', launcher, TOOLS / '安装.cs', labels]
    subprocess.run([str(x) for x in cmd], cwd=TOOLS, check=True,
                   env={**os.environ, 'TEMP': str(OUT), 'TMP': str(OUT)})
    check(packed.read_bytes() in exe.read_bytes(), '内嵌数据与中文包不一致')
    out = OUT / 'applique-fd-cn-v2.0.zip'
    files = [exe, TOOLS / '使用说明.txt', TOOLS / '还原原资源.cmd']
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for file in files:
            z.write(file, file.name)
    with zipfile.ZipFile(out) as z:
        check(z.testzip() is None and all(z.read(p.name) == p.read_bytes() for p in files), '发布包校验失败')
    print('发布包', out)
    print('SHA-256', hashlib.sha256(out.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='检查全部游戏文本并生成数据包，跳过编译')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    docs, flow, table = make_data()
    report('剧情核对.csv', ['译稿', '脚本', '对白', '旁白', '选项', '脚本 SHA-256'], table)
    packed = data_archive(assemble(docs, flow))
    launcher, labels = build_labels()
    if not args.check:
        release(packed, launcher, labels)


if __name__ == '__main__':
    main()
