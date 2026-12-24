import sys,struct,re,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from 读取 import Pac,n
def readtable(data):
 fields=n(data);types=[n(data,4*(i+1)) for i in range(fields)]
 assert all(t in (1,2) for t in types),set(types)
 x=4+fields*4
 result=[]
 while x<len(data):
  row=[]
  for t in types:
   if t==1:
    p=data.index(b'\0',x);row.append(data[x:p].decode('cp932'));x=p+1
   else:row.append(struct.unpack_from('<i',data,x)[0]);x+=4
  result.append(row)
 assert x==len(data)
 return types,result
ps=[]
def values(k,i):
 return list(dict.fromkeys(r[i] for p in ps for r in readtable(p.load(k+'.dat'))[1] if r[i]))

NAMES={a:c for a,b,c in [r.split('\t') for r in (ROOT/'姓名表.tsv').read_text('utf8').splitlines()[1:]]}
NAMES.update({'主人公&ﾋﾛｲﾝ以外':'其他角色','欠番':'空缺','デニーロ':'德尼罗','若いマープル':'年轻的马普尔','クッキー６ＩＳ':'库奇６ＩＳ','テルマ甲冑':'铠甲特尔玛','男性キャラ':'男性角色','女性キャラ':'女性角色','主人公＆ヒロイン以外':'其他角色','林沖':'林冲'})
def cn(s):return NAMES.get(s,s)
def init(src):
 global ps,helpmap
 ps=[Pac(src/('まじこいＡ－'+chr(0xff10+v)+'.pac')) for v in range(1,6)]
 j=values('button',6)+values('buttonex',11)
 zh='向上滚动|向下滚动|固定或解除固定面板|关闭窗口|播放语音|跳至上一选项|查看对话记录|开始自动播放|开始快进|跳至下一选项|打开存档菜单|打开读档菜单|打开设置菜单|返回标题画面|退出游戏|关闭菜单|结束自动播放|调节自动播放速度|结束快进|调节快进速度|全屏显示|全屏显示（固定宽高比和分辨率）|窗口显示|允许跳过所有文字|只跳过已读文字|调节文字显示速度|调节窗口不透明度|调节语音播放速度|调节总音量|跳至第１个存档|跳至第２５个存档|跳至第５０个存档|跳至第７５个存档|跳至自动存档|移动或交换存档|删除存档|编辑存档备注|转到系统设置|转到文字设置|转到声音设置|转到按键设置|恢复全部默认设置|隐藏缩略图和按钮|播放上一曲|播放音乐|播放下一曲|停止播放|结束幻灯片放映|显示上一张ＣＧ|显示下一张ＣＧ|调节幻灯片速度|进入ＣＧ鉴赏|进入音乐鉴赏|进入场景回想|进入剧情回顾|进入角色鉴赏'.split('|')
 zh+=['将窗口大小设为'+re.search('[0-9]+x[0-9]+',x)[0] for x in j[56:62]]+['自定义窗口大小']
 zh+='启动时自动读取最新存档|启动时进入标题画面|启用右侧快速存档面板|关闭右侧快速存档面板|启用左下角的快捷设置面板|关闭左下角的快捷设置面板|标记最新存档|不标记最新存档|显示菜单及按钮的操作提示|隐藏操作提示|在左下角显示错误等提示信息|隐藏提示信息|在左下角显示语音进度条|隐藏语音进度条|在左下角显示自动播放等待进度条|隐藏自动播放等待进度条|播放音乐时在右上角显示曲名|隐藏曲名|读取数据时显示加载画面|不显示加载画面|可改善部分环境下的缩略图画质，但会使存档变慢|使用Ａ型鼠标指针|使用Ｂ型鼠标指针|使用Ｃ型鼠标指针|使用Ｄ型鼠标指针|使用系统鼠标指针|滚轮低速滚动|滚轮正常滚动|滚轮高速滚动|调节菜单背景的红色分量|调节菜单背景的绿色分量|调节菜单背景的蓝色分量|恢复默认菜单背景色|调节菜单背景的不透明度|调节扫描线的不透明度|调节画面特效速度|调节立绘特效速度|调节窗口动画速度|调节菜单动画速度'.split('|')
 assert len(zh)==102
 zh+=[t+s for t in '存档|读档|快速存档|快速读档|移动存档|删除存档|恢复默认设置|跳至上一选项|跳至下一选项|快速跳转|返回标题|退出游戏'.split('|') for s in ('前确认','前不确认')]
 zh+='出现选项时自动存档|出现选项时不自动存档|读档前自动存档|读档前不自动存档|覆盖存档前自动备份原存档|覆盖存档前不备份|立绘定时眨眼|关闭眨眼|立绘口型跟随语音|关闭口型动画|遇到标点时稍作停顿|遇到标点时不停顿|显示文字下划线|隐藏下划线|关闭时，首次点击显示整句，再次点击进入下一句|显示或隐藏示例文字|启用后隐藏对话框，只播放语音|跳至下一选项时遇未读文字停止|跳转时不停在未读文字处|更换字体|关闭渐变|使用明亮渐变|使用普通渐变|使用深色渐变|使用普通字重|使用粗体|使用特粗体|关闭描边|使用细描边|使用粗描边|关闭阴影|使用淡阴影|使用浓阴影|在对话框右上角显示已读标志|隐藏已读标志|在对话框右下角显示等待输入标志|隐藏等待输入标志|调节背景音乐音量|调节音效音量|调节语音音量|调节循环语音音量|调节系统音效音量|调节系统语音音量|调节语音播放速度'.split('|')
 assert len(zh)==170
 zh+=['设置'+k+'键对应的'+s+'按键' for s in ('键盘','手柄') for k in 'ＡＢＣＤ']
 zh+=['设置'+k+'快捷键' for k in '临时隐藏|高速模式|截图|切换显示模式|存档|读档|设置菜单'.split('|')]
 zh[184]='指定打开设置菜单的快捷键'
 zh+=['将'+t+'设为'+s for t in '右键|中键|Ｂ键|Ｃ键|ＣＴＲＬ|ＳＨＩＦＴ'.split('|') for s in '隐藏对话框|自动播放|跳过已读|跳过全部'.split('|')]
 for i,t in enumerate(j[209:319],209):
  if i in (281,294):zh.append(zh[184 if i==281 else 181]);continue
  who=cn(t.split('の文字色')[0])
  color=next((c for a,c in zip('赤緑青','红绿蓝') if a+'色' in t),None)
  zh.append('调节'+who+'文字颜色的'+color+'色分量' if color else '恢复'+who+'的默认文字颜色')
 zh+='退出游戏时播放互动短剧|退出游戏时不播放互动短剧|跳至下一选项时遇到片头或片尾停止|跳至下一选项时跳过片头和片尾'.split('|')
 assert len(zh)==len(j)==323
 helpmap=dict(zip(j,zh))
songs='日常也特别|政令指定都市川神|快乐的伙伴们|多愁善感的我们|哀伤的叙事曲|童年时光|大危机|不羁的班级|活力四射|武神栖居之寺|出阵！|那份温暖！|大和无双|危险地带|我爱川神|男儿当如此|晚霞中的失忆|盛夏来临|九鬼神乐２０１２|迈向辉煌的未来|来睡个午觉吧|寂寥平原|德国猎犬|名门的旋律|直江一族|源义经|坛之浦|生存下去吧|替天行道|真刀真枪的较量|奥义乱舞|大决斗|赌上最强之名|终焉综合征|极其不祥的预感|血脉觉醒|你又变强了|冲破逆境|勇气的赞歌|遥远的旅途|风间家族|川神的天空|吊儿郎当的２－Ｆ|温柔的风|绯红的天空|我们的夏天|黑色骏马与日本刀|激战中的武士少女|为了成为你的英雄|成长的心|衣川|源氏笛|忍者村|恋爱Ａ要动真格（抒情版）|进化'.split('|')
def vers(s):return ['恋爱Ａ要动真格（'+t+'版）' for t in s.split('|')]
songs+=vers('Ａ－１|弁庆|安昙|沙也佳')+['找到神的那一天','战场重现','CYBER BATTLE','风穿过身体','欢乐时光']+vers('Ａ－２|清楚|霸王|纹白|ＩＳ')
songs+=['涟漪','当心，这位女士是猛禽','群雄逐鹿','献给优雅勇敢之人的曲子','暖洋洋的好天气']+vers('Ａ－３|李|斯泰茜|燕')
songs+=['午夜十二点的女仆','午夜十二点的女仆（伴奏）','一百零八魔星','南国主题曲','烟花师之魂']+vers('Ａ－４|林冲|焰')+['源氏大战','与不幸共舞','猎犬们','猎犬之舞',songs[9]]+vers('Ａ－５|义经|天衣|马尔吉特')+['因为恋爱要动真格（小杉版）']
assert len(songs)==96
def targets(p):
 for name,fields in {'button':{6:helpmap.get},'buttonex':{11:helpmap.get},'key':{0:lambda s:s.replace('テンキー','小键盘')},'eventtype':{0:lambda s:cn(s.split('ルート')[0])+'线'+s.split('ルート')[1]},'char':{0:cn},'fontcolor':{0:cn,1:cn},'system':{410:lambda s:'这是一段示例文字。',411:lambda s:'文字将按自动播放的间隔显示，请据此调整速度。'},'bgm':{1:None}}.items():
  file=name+'.dat';types,rows=readtable(p.load(file))
  updates={}
  for i,r in enumerate(rows):
   for field,func in fields.items():
    t=r[field]
    if not t:continue
    z=func(t) if func else songs[i]
    assert z and not re.search('[ぁ-ゖァ-ヺｦ-ﾟ]',z),(name,t,z)
    if t!=z:updates[i,field]=z
  yield file,types,rows,updates
def encode(types,rows):
 return struct.pack('<I',len(types))+b''.join(struct.pack('<I',t) for t in types)+b''.join((x.encode('cp932')+b'\0') if isinstance(x,str) else struct.pack('<i',x) for r in rows for x in r)
def config(p,back,decode):
 out={f:p.load(f) for f in p.index};counts={}
 for file,types,rows,updates in targets(p):
  assert encode(types,rows)==out[file],file
  for (i,c),z in updates.items():rows[i][c]=z.translate(back)
  out[file]=encode(types,rows)
  t,r=readtable(out[file]);assert t==types and rows==r
  for (i,c),z in updates.items():assert r[i][c].translate(decode)==z
  counts[file]=len(updates)
 return out,counts
