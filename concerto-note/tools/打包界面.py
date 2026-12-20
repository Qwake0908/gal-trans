"""本作的流程图、物品和中文显示。仅从界面目录读取对照稿。"""
from pathlib import Path
from zipfile import ZipFile
import json
import re

ROOT = Path(__file__).resolve().parent
TITLE = '协奏曲笔记'
UTF8_CSV = {'flow_blocks.csv','flow_chains.csv','charinit.csv','charlevel.csv','charanim.csv',
            'cglist.csv','scenelist.csv','soundlist.csv'}


def rows(name):
    text = (ROOT.parent/'界面'/f'{name}.yaml').read_text('utf-8-sig')
    result = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith('- '):
            result.append({})
        key, value = line[2:].split(': ', 1)
        item = json.loads(value)
        if not isinstance(item, str) or not item.strip() or '\r' in item or '\0' in item:
            raise ValueError(f'{name} 第 {len(result)} 条为空或含非法字符')
        result[-1][key] = item
    return result


def quote(text):
    return json.dumps(text, ensure_ascii=False)


def build_ui():
    with ZipFile(ROOT/'界面模板.zip') as z:
        source = {name: z.read(name).decode('utf-8') for name in z.namelist()}
    if len(source) != 190:
        raise ValueError('请核对界面模板.zip')
    def change(file, old, new):
        if old not in source[file]:
            raise ValueError(f'{file} 中未找到原文 {old!r}')
        source[file] = source[file].replace(old, new)

    # 根目录的 AppConfig 可能先被原版读到。两个入口使用同一个窗口标题，存档 ID 不变。
    change('AppConfig.tjs', 'global.ENV_GameName  = "コンチェルトノート";',
           'global.ENV_GameName  = ' + quote(TITLE) + ';')
    change('Config.tjs', ';global.config_version =',
           ';global.ENV_GameName = ' + quote(TITLE) + ';\r\n;global.config_version =')

    # 引擎先于补丁注册路径。只补登记日语语音目录，避免旧剧情盖过汉化。
    voice = re.findall(r'^\s*"(voice/[^"]+)"', source['Storages.tjs'].split('*/',1)[1], re.M)
    if len(voice) != 44:
        raise ValueError('请核对原作的语音目录')
    source['Config.tjs'] += '\r\nsetupSubFolders(' + quote(voice) + ');\r\n'

    # csvParser 插件需显式指定 UTF-8，无法直接按 KAG 文本的 UTF-16 来读。
    for filename in ('charinit.csv','charlevel.csv','charanim.csv','flow_blocks.csv','flow_chains.csv'):
        change('exstand.tjs' if filename.startswith('char') else 'flowchart.tjs',
               f'.parseStorage("{filename}")', f'.parseStorage("{filename}", true)')
    change('pagebase.tjs','function readCsv() {','function readCsv(cnStorage) {')
    change('pagebase.tjs','csv.parseStorage(...);','csv.parseStorage(cnStorage, true);')

    # 前三列由程序用来跳转和定位。后三列分别绘制，不用中文逗号分隔。
    name = 'flow_blocks.csv'
    data = source[name].splitlines()
    out = []
    for original, row in zip(data, rows('流程图'), strict=True):
        key, x, y, a, b, c = original.split(',')
        if row['id'] != key or row['ja'] != '\n'.join([a,b,c]).rstrip('\n'):
            raise ValueError(f'{key} 的流程图原文或顺序不符')
        lines = row['zh'].split('\n')
        if len(lines) > 3 or any(ch in row['zh'] for ch in ',\t"'):
            raise ValueError(f'{key} 的提示限三行，不可含英文逗号、制表符或双引号')
        out.append(','.join([key,x,y] + lines + ['']*(3-len(lines))))
    source[name] = '\r\n'.join(out) + '\r\n'

    flow = 'flowchart.tjs'
    items = rows('物品栏')
    ids = re.findall(r'^\s*"([^"]+)"', source[flow].split('global.ItemListNames = [')[1].split('];')[0],re.M)
    if len(items) != 29 or ids != [r['name_ja'] for r in items]:
        raise ValueError('物品原名或顺序不符')
    for i,row in enumerate(items,1):
        if row['id'] != f'{i:02}':
            raise ValueError('物品编号不符')
        change(flow,quote(row['ja']),quote(row['zh']))
    # 不改 ItemListNames。原日文名仍用于 CheckItem、存档以及分支判定。
    display = ','.join(quote(r['name_zh']) for r in items)
    change(flow,'global.ItemListDescriptions = [',
           'global.CNItemNames = ['+display+'];\r\nglobal.ItemListDescriptions = [')
    change(flow,'var name = global.ItemListNames[num-1];','var name = global.CNItemNames[num-1];')
    change(flow,'var itemNames = global.ItemListNames;','var itemNames = global.CNItemNames;')
    change(flow,'var text = global.ItemListDescriptions[num-1];',
           'var text = global.CNItemNames[num-1] + "\\n" + global.ItemListDescriptions[num-1];')

    names, labels = {}, {}
    for row in rows('姓名与提示'):
        file, ja, zh = row['file'], row['ja'], row['zh']
        if file == '姓名':
            names[ja] = zh
        elif file == '标签':
            labels[ja] = quote(zh)
        else:
            if re.findall(r'\$\{[^}]*\}|%[0-9]*[ds%]',ja) != re.findall(r'\$\{[^}]*\}|%[0-9]*[ds%]',zh):
                raise ValueError(f'{file} 文本占位符不符 {ja}')
            if file in ('custom.tjs','Override.tjs','system.tjs','flowrate.ks'):
                change(file, quote(ja), quote(zh))
            else:
                change(file, ja.replace('\n','\\n'), zh.replace('\n','\\n'))
    pairs = ', '.join(quote(k)+' => '+quote(v) for k,v in names.items() if k!=v)
    change('custom.tjs','function dispNameFilter(name) { return name; }',
           'global.CNNames = %['+pairs+'];\r\nfunction dispNameFilter(name) { '
           'var n = global.CNNames[name]; return n === void ? name : n; }')

    # 中文版第一次读取旧设置时只接管原有的默认字体。之后记住玩家自己的选择。
    change('Config.tjs',';global.config_version =', ';global.cnFace = "Noto Sans SC Medium";\r\n;global.config_version =')
    change('Config.tjs',';userFace = "ＭＳ ゴシック";',';userFace = global.cnFace;')
    change('Config.tjs',';fontName = "ＭＳ Ｐゴシック";',';fontName = global.cnFace;')
    change('Config.tjs',';showFixedPitchOnlyInFontSelector = true;', ';showFixedPitchOnlyInFontSelector = false;')
    history = 'historyLayer = new HistoryLayer(this, fore.base);'
    change('MainWindow.tjs',history, '''
        var cnFonts = fore.base.font.getList(fsfNoVertical | fsfTrueTypeOnly);
        if (cnFonts !== void && cnFonts.find(global.cnFace) < 0) {
            var cnChoices = ["Noto Sans SC", "微软雅黑", "Microsoft YaHei UI", "黑体", "SimHei"];
            for (var cnI=0; cnI<cnChoices.count; cnI++) {
                if (cnFonts.find(cnChoices[cnI]) >= 0) {
                    global.cnFace = cnChoices[cnI];
                    break;
                }
            }
        }
        ''' + history)
    change('default.tjs','kag.chDefaultFace = "ＭＳ ゴシック";',
           'kag.chDefaultFace = global.cnFace;\r\n\tkag.setMessageLayerUserFont();')
    load = 'chDefaultFace = scflags.chDefaultFace if scflags.chDefaultFace !== void;'
    change('MainWindow.tjs', load, load + '\r\n' + '''
        if (scflags.cnFaceSet !== 2) {
            if (chDefaultFace == "SimSun-ExtB" || chDefaultFace == "ＭＳ ゴシック" ||
                chDefaultFace == "ＭＳ Ｐ明朝" || chDefaultFace == "Unifont Smoonth" ||
                (scflags.cnFaceSet == 1 && chDefaultFace == "黑体") ||
                chDefaultFace == "Unifont Smooth" || chDefaultFace == "")
                chDefaultFace = global.cnFace;
            scflags.cnFaceSet = 2;
        }'''.replace('\n','\r\n'))
    change('custom.tjs','"ＭＳ Ｐゴシック"','global.cnFace')
    change('flowrate.ks','face="ＭＳ ゴシック"','face=&kag.chDefaultFace')
    change(flow,'.face   = "ＭＳ ゴシック";','.face   = kag.chDefaultFace;')

    # 旧版吉里吉里按字号裁切。把中文字体的基线移回行框内，保持字距、换行和点击位置。
    source['Config.tjs'] += '''
global.cnLift = function(name, size) {
    if (size < 0) size = -size;
    if (name == "Noto Sans SC Medium" || name == "Noto Sans SC") return (size+2)>>2;
    if (name == "微软雅黑" || name == "Microsoft YaHei UI") return (size+3)\\6;
    return 0;
};
'''
    change('MessageLayer.tjs', 'draw(x, 0, text);', 'draw(x, -global.cnLift(font.face,font.height), text);')
    change('MessageLayer.tjs', 'll.drawText(dx, dy, ch,',
           'll.drawText(dx, dy - (vert ? 0 : global.cnLift(llfont.face,fontSize)), ch,')
    change('SelectLayer.tjs', 'var y = (height-th)>>1;',
           'var y = ((height-th)>>1) - global.cnLift(font.face,font.height);')
    change(flow, 'drawButtonCaptionWithAlign(rate, 0, 0,,',
           'drawButtonCaptionWithAlign(rate, 0, -global.cnLift(rate.font.face,13),,')
    for pos in ('pad',' t2',' t3',' t4'):
        change(flow, f'.drawText(pad, {pos},',
               f'.drawText(pad, {pos} - global.cnLift(kag.chDefaultFace,.font.height),')

    # 原图上的日文标签改由引擎绘制，沿用控件位置、焦点、快捷键和命中区域。
    title = labels['アイテム一覧']
    popup = labels['フローチャートが更新されました']
    change(flow,'var rate = cur.names.rate;', '''
        var cnButton = cur.names.showitem;
        if (cnButton !== void) {
            cnButton.font.face = kag.chDefaultFace;
            cnButton.font.height = 16;
            for (var k=0; k<3; k++)
                cnButton.fillRect(k*cnButton.width+12, 12, 98, 18, k == 2 ? 0xff75f4ff : 0xffffffff);
            drawButtonCaptionWithAlign(cnButton, 0, -global.cnLift(cnButton.font.face,16),, '''+title+''', 0x00567B, 255, true);
        }
        var rate = cur.names.rate;''')
    change(flow,'var ui = uiload(%[ storage:"itemlist" ]);', '''
        var ui = uiload(%[ storage:"itemlist" ]);
        var cnCaption = names["caption"];
        if (cnCaption !== void) {
            cnCaption.fillRect(0, 0, cnCaption.imageWidth, cnCaption.imageHeight, 0);
            cnCaption.font.face = kag.chDefaultFace;
            cnCaption.font.height = 36;
            drawButtonCaptionWithAlign(cnCaption, 12, -global.cnLift(cnCaption.font.face,36), 4, '''+title+''', 0xFFFFFF, 255, true, 255, 0x124879, 2, 1, 2);
        }''')
    change(flow,'loadImages("flow_updated");', '''
        setImageSize(185,26);
        fillRect(0,0,185,26,0xCC063755);
        font.face = kag.chDefaultFace;
        font.height = 17;
        drawText(17,4-global.cnLift(font.face,17),'''+popup+''',0xD9FFFF,255,true,255,0x007591,1,1,1);''')
    return {n:s.replace('\r\n','\n').replace('\n','\r\n').encode('utf-8' if n in UTF8_CSV else 'utf-16')
            for n,s in source.items()}
