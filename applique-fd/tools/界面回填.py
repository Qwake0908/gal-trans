"""回填游戏界面，保留资源名、内部键和触发条件。"""
from pathlib import Path
from collections import defaultdict, Counter
from 译稿 import UI, parse, parts, check
import re, json

def original(name,ls):
    # 参考稿含生日事件更新。先重现本机原始脚本，再核对并保留原逻辑。
    a=ls[:]
    if name=='custom.tjs':
        check(a[397].startswith('function IsBirthDayChanged(') and 'tf.last_birth' in a[451],name)
        a=a[:397]+['']+a[401:451]+['\t\ttf.title_no_reload = true;']+a[453:]
    if name=='brows.ks':a[148]=a[148].replace('text=取消','text=キャンセル')
    return a


def text(s):return s.replace('\n',r'\n')


def quoted(s):return json.dumps(s,ensure_ascii=False)


def change(ls,n,old,new):
    check(old in ls[n-1],n,old,ls[n-1])
    ls[n-1]=ls[n-1].replace(old,new,1)


def help_tags(s):
    result=[]
    for t in re.findall(r'(?<!\[)\[(?!\[)([a-zA-Z_][^\]]*)\]',s):
        t=re.sub(r'''((?:text|game|hint|default)=)(?:&?'[^']*'|"[^"]*"|[^ \]]+)''',r'\1@',t)
        result.append(t)
    return Counter(result)


def localized_line(name,lines,r):
    k=r['id']; n=int(k.split(':')[1]); j,z=text(r['ja']),text(r['zh'])
    check(z and not any(c in z for c in ('\r','\x00','�')),k)
    if name.endswith(('.tjs','.func')):
        check(not any(c in z for c in ('"',"'")),k)
        params=r'\$\{[^}]+\}|%\.?\d*[ds]'
        check(sorted(re.findall(params,j))==sorted(re.findall(params,z)),k,'动态字段')
    if name.endswith('.ks'):check(help_tags(j)==help_tags(z),k,'链接或命令变化',help_tags(j),help_tags(z))
    if k=='MainWindow.tjs:3502':
        a,b=z.split('$'+'{getHistoryOfStorePage()}')
        change(lines,n,'"「"+  getHistoryOfStorePage() + "」まで戻りますか?"',quoted(a)+' + getHistoryOfStorePage() + '+quoted(b))
    elif name=='MyYesNoDialog.tjs' and 414<=n<=424:
        # 这些字符串也是查找键，保留日文键，添加中文别名。
        row=lines[n-1];check(j in row and '=>' in row,k)
        lines[n-1]=row+' '+row.strip().replace(j,z,1)
    elif k in ('custom.tjs:0253','backlog.tjs:0016'):
        line=lines[n-1];check(j in line and 'yesnoMap' in line,k)
        lines[n-1]=line+' '+line.strip().replace(j,z,1)
    else:change(lines,n,j,z)


def build_ui():
    ui=parse(UI/'界面文本.yaml');hp=parse(UI/'帮助文本.yaml');sv=parse(UI/'立绘鉴赏.yaml')
    check(len(ui)==261 and len(hp)==190 and len(sv)==229,'界面条数改变')
    source = {path.split('/', 1)[1]: raw.decode('utf-8').split('\n')
              for path, raw in parts.items() if path.startswith('interface/')}
    check(len(source) == 27, '界面模板数不符')
    log = []
    output = {}
    lookup = defaultdict(dict)
    def record(row,target):log.append((row['id'],row['source'],row['type'],target,row['zh']))
    for r in ui+hp:
        fn=Path(r['source']).name
        if fn=='启动器.cs':record(r,'中文启动器 / 窗口菜单');continue
        if fn=='Initialize.tjs':record(r,'引擎原提示对照，重复启动由中文启动器处理');continue
        if fn=='default.tjs':
            lookup['voice'][r['ja']]=r['zh'];record(r,'语音设置 / 悬停提示');continue
        localized_line(fn,source[fn],r)
        record(r,'Interface/'+fn)
    def add(group,key,val):
        check(key and val,group,key)
        if key in lookup[group]:check(lookup[group][key]==val,group,key)
        lookup[group][key]=val
    for r in sv:
        g={'地点':'stage','时段':'time','表情':'face','角色':'char','服装':'dress','姿势':'diff','远近':'level'}[r['type']]
        # 游戏先按同组表情补齐编号，显示时再翻译，避免覆盖同组的无编号表情。
        keys=[r['ja']] if g=='face' else r.get('keys',[r.get('key',r['ja'])])
        for key in keys:add(g,key,r['zh'])
        record(r,'立绘鉴赏 / '+ ('悬停提示' if g in ('char','dress','diff','level')else '文字'))
    lookup['voice'].update(lookup['char'])
    code=[]
    for name,data in sorted(lookup.items()):
        code.append('global.twCN_'+name+' = %['+', '.join(quoted(k)+' => '+quoted(v) for k,v in data.items())+'];')
    code.append('global.twCNText = function(group, key, alt) { var v = global["twCN_"+group][key]; if (v !== void && v != "") return v; return alt !== void ? alt : key; };')
    code.append('global.twCNDepth = '+json.dumps([r['zh'] for r in sv if r['type']=='远近'],ensure_ascii=False)+';')
    custom=source['custom.tjs']
    change(custom,49,'global.SystemDefaultFontFace = list[0]','global.SystemDefaultFontFace = "Noto Sans SC"')
    change(custom,852,'name == tag ? hint : ""','global.twCNText("voice",name)+(name == tag ? "\\n"+hint : "")')
    change(custom,1129,'target.font.face = "マルベリ"','target.font.face = "Noto Sans SC"')
    change(custom,1155,'var w = target.width','target.font.face = "Noto Sans SC"; var w = target.width')
    change(custom,3282,'drawFaceText(btn, text)','drawFaceText(btn, global.twCNText("face",text))')
    change(custom,3340,'btny, caption,','btny, global.twCNText("stage",tag,caption),')
    change(custom,3361,'_panelsy*(y++), caption,','_panelsy*(y++), global.twCNText("time",name,caption),')
    done=[r['zh'] for r in ui if r['id'] in ('MyYesNoDialog.tjs:0423','MyYesNoDialog.tjs:0424')]
    change(custom,243,'AskMove:', 'DoneQSave:'+quoted(done[0])+', DoneQLoad:'+quoted(done[1])+', AskMove:')
    # 角色、服装、姿势和远近按钮使用贴图。保留图片，附加文字提示。
    ex=source['exchview.tjs']
    change(ex,661,'toggleButtonIndex(names, base, idx, vis, _getPropItem(tag, "Enabled"));',
        'toggleButtonIndex(names, base, idx, vis, _getPropItem(tag, "Enabled")); '+
        'var cnLabels = (tag=="Level") ? global.twCNDepth : _getPropItem(tag, "List"); '+
        'if (cnLabels !== void && cnLabels != null) { for (var ci=0;ci<cnLabels.count;ci++) { '+
        'var cbn=names[base+ci], t=cnLabels[ci]; if (cbn !== void && typeof t=="String" && t!="" && t!="-") '+
        'cbn.hint = tag=="Level" ? t : global.twCNText(base,t); } }')
    # 启用游戏自带帮助目录。
    change(source['Config.tjs'],478,'helpIndexMenuItem.visible = false','helpIndexMenuItem.visible = true')
    change(source['MyYesNoDialog.tjs'],429,'"まで戻りますか?" => "AskBackTo"','"まで戻りますか?" => "AskBackTo", "要返回「" => "AskBackTo"')
    for name,ls in source.items():
        if name=='custom.tjs':ls=original(name,ls)
        s='\r\n'.join(ls)
        check('\0'not in s and '�'not in s,name)
        output[name]=s.encode('utf-16')
    print('UI',len(log),'Interface files',len(output), 'matched templates',len(source))
    return output,'\n'.join(code)+'\n',log
