const fs=require('fs'),{GlobalFonts,createCanvas,loadImage}=require('@napi-rs/canvas')
const {events,skits}=require('./标题.cjs'),songs=JSON.parse(fs.readFileSync('曲名.json','utf8'))
const src='tmp/ui/',dst='界面/中文/'
fs.mkdirSync(dst,{recursive:true})
for(let [f,id] of [['msyhbd.ttc','Ya'],['simkai.ttf','Kai'],['STXINGKA.TTF','Brush']])if(!GlobalFonts.registerFromPath('C:/Windows/Fonts/'+f,id))throw Error(f)
let c,g,im,key,count=0
async function open(k,bg=k){
 key=k;im=await loadImage(src+(bg||k)+'.png');c=createCanvas(im.width,im.height);g=c.getContext('2d');if(bg)g.drawImage(im,0,0)
}

async function buttons(){
 for(let [i,t] of '开始游戏|继续游戏|环境设置|操作教程|鉴赏模式|退出游戏|CG 鉴赏|音乐鉴赏|场景回想|剧情回顾|互动短剧|影片鉴赏|生日模式|A 系列介绍|返回'.split('|').entries()){
  await open('titlemenu_'+i,false)
  const grad=g.createLinearGradient(0,-15,0,14);grad.addColorStop(0,'#fff');grad.addColorStop(.55,'#fffefa');grad.addColorStop(1,'#c0c6eb')
  for(let [color,sw,shade] of [['#ffffffe6',10,3],['#1a214d',6,2],['#303a70',4,0],[grad,1,0]])
   tx(t,120,21.7,32,220,grad,color,sw,'Kai','center',shade)
  save()
 }
 for(let [n,t] of Object.entries({11:'弁庆',12:'安昙',13:'黛沙也佳',21:'霸王／清楚',22:'库奇４ＩＳ',23:'纹白',31:'李',32:'斯泰茜',33:'燕',41:'林冲',42:'焰',51:'马尔吉特',52:'义经',53:'天衣'})){
  await open('name'+n,'name31')
  // 保留下方墨迹，用单字底图的空白笔触取代旧字
  const layer=g.getImageData(0,0,300,136),pix=layer.data
  for(let y=0;y<82;y++){
    const start=128-Math.round(4+4*Math.sin(y*1.4)),end=206+Math.round(6+5*Math.cos(y*2.1))
    for(let x=start;x<end;x++){
      const i=(y*300+x)*4
      const from=x<170?x-59:x+57
      const f=(300*y+from)*4
      const a=Math.min(1,(x-start)/5,(end-x)/5,(82-y)/6)
      for(let k=0;k<4;k++)pix[i+k]=pix[i+k]*(1-a)+pix[f+k]*a
    }
  }
  g.putImageData(layer,0,0)
  tx(t,164,40,59,252,white,'#08080a',3,'Kai','center',5);save()
 }
 for(let [i,t] of skits.entries()){
  await open('kakeai'+String(i).padStart(3,'0'),false);g.drawImage(await loadImage(src+'bgmthumbnail.png'),0,0)
  tx(t,180,17,23,287,'#403638',white,3.8,'Ya','center',3);save()
 }
 for(let [n,L] of Object.entries({bgmname:songs,playbgmname:songs,eventname:events[0],eventname2:events[1],eventname3:events[2],eventname4:events[3],eventname5:events[4]})){
  await open(n,false)
  L.forEach((t,i)=>{let x=Math.floor(i/50)*360+180,y=i%50*35+17.5,play=n.startsWith('play')
  tx(t,x,y,22,346,play?'#d73455':white,play?white:'#31282b',2.7,'Ya','center',1.6)})
  save()
 }
 for(let [n,L] of Object.entries({
  systembarbutton:['标题','退出','返回'],back:['返回'],soundbarbutton:['返回'],controlbarbutton:['存档','读档','设置'],
  extramodebarbutton:['CG 鉴赏','音乐鉴赏','场景回想','剧情回顾','角色鉴赏']
 })){
  await open(n)
  for(let y=0;y<c.height;y+=30)L.forEach((t,i)=>{
   let x=c.width-(L.length-i)*80;stripe(x+5,y+4,70,22,x+4,1)
   tx(t,x+40,y+15,17,68,'#433733','#fff6de',1.2,'Ya','center',1)})
  save()
 }
 await open('tabbarbutton')
 let row=(y,w,L,from)=>L.forEach((t,i)=>{let x=i*w
 if(from!==undefined){g.clearRect(x,y,w,30);g.drawImage(im,from,y,w,30,x,y,w,30)}
 else stripe(x+5,y+4,w-10,22,x+5,2)
 tx(t,x+w/2,y+15,17,w-14,y==90?'#741d28':'#433733','#fff6de',1.2,'Ya','center',1)})
 row(0,100,['系统','文字','声音','按键设置'])
 stripe(325,34,70,22,300,3);tx('自动',360,45,17,69,'#433733',white,1)
 row(60,160,['恢复默认设置']);row(90,80,['移动','删除','编辑']);row(120,80,['移动','删除','编辑'],240)
 save()
 for(let [n,L] of Object.entries({titlebar:['存档','读档','环境设置','CG 鉴赏','音乐鉴赏','场景回想','剧情回顾','影片鉴赏','互动短剧'],kakeai:['互动短剧']})){
 await open(n);let frame=await loadImage(src+'bgmthumbnail.png')
 L.forEach((t,i)=>{let y=35*i;g.clearRect(0,y,280,35);g.drawImage(frame,0,y,280,35);tx(t,140,y+17,24,199,'#433733',white,1,'Ya','center',2)});save()
 }
}
async function notices(){
 const first=await loadImage(src+'attention_00.png')
 const a=createCanvas(800,600).getContext('2d');a.drawImage(first,0,0)
 // 背景花纹横向重复 150 像素，纵向 212 像素。
 const orig=a.getImageData(0,0,800,600).data
 for(let i=0;i<=26;i++){
  await open('attention_'+String(i).padStart(2,'0'))
  const data=g.getImageData(0,0,800,600),b=data.data
  for(let [x0,y0,x1,y1] of [[87,68,693,248],[114,248,661,292],[201,320,588,421],[245,442,555,477],[155,474,630,508]]){
   for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
    let k=(x+y*800)*4
    if(x>505&&y>288){
      let common=false
      for(let yy=-2;yy<=2;yy++)for(let xx=-2;xx<=2;xx++){
       let h=k+4*(xx+yy*800)
       if((orig[h]<144||orig[h+2]>183)&&Math.abs(b[h]-orig[h])<38&&Math.abs(b[h+1]-orig[h+1])<38&&Math.abs(b[h+2]-orig[h+2])<38)common=true
      }
      if(!common)continue
    }
    let u=39+(x-39)%150,v=295+((y-295)%212+212)%212
    if(v>=442&&u>150)v-=212
    let l=(u+v*800)*4
    if(v<295){u+=150;v-=212;l=(u+v*800)*4}
    if(l<0 || orig[l]<174 || orig[l]>228 || orig[l+2]>orig[l+1]){l=((x%60+43)+(y%59+300)*800)*4}
    for(let z=0;z<3;z++)b[k+z]=orig[l+z]
   }
  }
  g.putImageData(data,0,0)
  g.save();g.beginPath();g.roundRect(117,441,521,67,23);g.fillStyle='#bda377';g.fill();g.lineWidth=1;g.strokeStyle='#f4deb6';g.stroke();g.restore()
  for(let [t,y] of [['未满１８周岁者',97],['请勿游玩本作品。',161]]){
    tx(t,400,y,46,612,'#ed1015','#170e13',5,'Kai','center',3)
    tx(t,400,y,46,612,'#ed1015','#fff1e7',1.2,'Kai')
  }
  for(let [t,y] of [['本作品纯属虚构，与现实中的',224],['人物、团体等均无关联。',269]])tx(t,385,y,31,570,'#8ad5ff','#161e2d',3.8,'Ya','center',2)
  for(let [t,y] of [['近年来，利用文件共享软件等实施的',341],['侵权行为频发，已有多人因此被捕',371],['或受到刑事处罚，请务必注意。',401],['如发现侵权行为，请联系本公司所属的',461],['日本计算机软件伦理机构。',491]])tx(t,y<440?334:376,y,23,436,white,'#08111c',3,'Ya','center',2)
  save()
 }
}
async function covers(){
 for(let v=1;v<=5;v++){
  await open('base'+v)
  g.save();g.translate(v==5?300:0,0);if(v==2){g.translate(3,1);g.scale(.90,.90)}
  // 绕开原版 A 字和分卷徽章，在前景嵌入双色题字。
  g.beginPath();g.moveTo(33,151);g.bezierCurveTo(28,80,52,39,101,37);g.bezierCurveTo(136,19,168,42,190,37);g.lineTo(222,44);g.lineTo(251,65);g.quadraticCurveTo(294,71,289,110);g.lineTo(296,122);g.lineTo(286,140);g.lineTo(231,190);g.lineTo(227,201);g.quadraticCurveTo(140,219,92,211);g.quadraticCurveTo(45,201,33,151);g.closePath()
  let bg=g.createLinearGradient(90,33,183,204);bg.addColorStop(0,'#fffefa');bg.addColorStop(.6,'#fff8fb');bg.addColorStop(1,'#ffe5f2')
  g.shadowColor='#c5154080';g.shadowBlur=6;g.fillStyle=bg;g.fill();g.shadowBlur=0;g.lineWidth=2;g.strokeStyle='#fff';g.stroke();g.strokeStyle='#f78ba7';g.lineWidth=1.5;g.beginPath();g.moveTo(57,91);g.bezierCurveTo(111,10,271,26,286,63);g.moveTo(259,149);g.bezierCurveTo(193,237,52,213,32,170);g.stroke()
  g.translate(162,118);g.rotate(-.119)
  for(let [t,x,y,sz,w,colors] of [['认真',-56,-35,76,124,['#ff2426','#80020f']],['和我',67,-24,66,110,['#2677ff','#180582']],['谈恋爱！',-4,42,76,229,['#ff252c','#ad001c']]]){
    let paint=g.createLinearGradient(0,-sz*.4,0,sz*.42);paint.addColorStop(0,colors[0]);paint.addColorStop(1,colors[1])
    for(let [sw,out,sh] of [[10,'#23141a',3],[7,'#fff',0],[3,paint,0]])tx(t,x,y,sz,w,paint,out,sw,'Brush','center',sh)
  }
  g.restore();save()
 }
}
async function main(){await config();await prompts();await buttons();await notices();await covers();console.log(count,'张中文界面图')}
setImmediate(()=>main().catch(e=>{console.error(e);process.exitCode=1}))
function save(){
 const b=c.toBuffer('image/png'),a=fs.readFileSync(src+key+'.png')
 if(!a.subarray(16,24).equals(b.subarray(16,24)))throw Error(key)
 fs.writeFileSync(dst+key+'.png',b);count++
}
const ink='#251e23',white='#fffefa',gold='#584738'
function tx(t,x,y,sz,w,fill=ink,stroke=white,sw=2,font='Ya',align='center',shadow=0){
 if(!t)return
 g.save();g.font=sz+'px '+font;g.textBaseline='alphabetic';g.textAlign='left';g.lineJoin='round';g.lineCap='round'
 let m=g.measureText(t),width=m.width,h=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent
 g.translate(x,y);g.scale(Math.min(1,w/width),Math.min(1,sz/h))
 let X=0-(align=='center'?width/2:align=='right'?width:0),Y=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2
 if(shadow){g.shadowBlur=shadow;g.shadowColor='#201624ce';g.shadowOffsetY=1}
 if(sw){g.lineWidth=sw;g.strokeStyle=stroke;g.strokeText(t,X,Y)}
 g.shadowColor='transparent';g.fillStyle=fill;g.fillText(t,X,Y)
 g.restore()
}
function stripe(x,y,w,h,sx,ww=2,sy=y){g.clearRect(x,y,w,h);g.drawImage(im,sx,sy,ww,h,x,y,w,h)}
function erase(x,y,end,from,to,hh=18){
 let start=y-Math.floor(hh/2),ww=to-from
 for(let a=x;a<end;a+=ww){let w=Math.min(ww,end-a);stripe(a,start,w,hh,from,w)}
}
function head(y,t,end=292){
 erase(114,y,end,405,612,29);tx(t,117,y,25,460,white,'#6b533e',1.6,'Kai','left',3)
}
function right(y,L,x=296,start=122,from=330,to=620){
 L.split('|').forEach((t,i)=>{let h=y+20*i;erase(start,h,x+4,from,to);tx(t,x,h,14,x-start,ink,white,2.8,'Ya','right')})
}
function left(y,L,x=229,end=676){
 L.split('|').forEach((t,i)=>{let h=y+20*i;erase(x-3,h,end,102,180);tx(t,x,h,14,end-x,ink,white,2.8,'Ya','left')})
}
function slider(y,L,fade=false){
 L.split('|').forEach((t,i)=>{let h=y+20*i;erase(80,h,251,670,688);erase(630,h,668,670,688)
 tx(t,205,h,14,113,ink,white,2.7,'Ya','right');tx(fade?'淡':'慢',231,h,14,33);tx(fade?'浓':'快',650,h,14,33)})
}
async function config(){
 await open('configmenu01')
 head(70,'功能与显示');right(100,'显示模式|窗口大小|启动时自动读档|快速存档面板|快捷设置面板|最新存档标志|操作提示|信息提示|语音进度条|自动播放等待条|显示曲名|加载画面|退出时的互动短剧')
 head(370,'后台运行');left(400,'窗口失去焦点时继续运行游戏|窗口失去焦点时继续播放声音|全屏时将鼠标指针限制在游戏画面内|全屏时切换窗口自动最小化|最小化到系统托盘|禁用屏幕保护和节能模式|保存存档缩略图时使用插值处理|锁定窗口大小')
 head(574,'鼠标');right(610,'鼠标指针');right(650,'滚轮速度');left(670,'不使用鼠标时隐藏指针')
 head(700,'菜单背景');slider(750,'不透明度|扫描线',true)
 head(800,'演出速度');slider(830,'画面|角色立绘|窗口|菜单')
 head(920,'确认提示');right(950,'存档|读档|快速存档|快速读档|移动存档|删除存档|恢复默认设置|跳至上一选项|跳至下一选项|快速跳转|返回标题|退出游戏')
 head(1200,'自动存档');right(1230,'出现选项时|读档前|覆盖存档前');save()
 await open('configmenu02')
 head(70,'文字显示');slider(100,'文字显示速度');right(120,'快进范围|标点停顿|文字下划线')
 left(180,'长按鼠标左键或 A 键时仅跳过文字|文字显示过程中，按鼠标左键或 A 键直接进入下一句|已读文字以最快速度显示|自动跳过已读文字')
 head(310,'自动播放');slider(340,'自动播放速度');left(360,'选完选项后关闭自动播放|自动播放时不等待语音结束|自动播放时隐藏有语音的台词')
 head(430,'快进');slider(460,'快进速度');left(480,'选完选项后停止快进|快进时不播放语音')
 head(530,'跳至下一选项',380);right(560,'未读文字|片头与片尾',296,118)
 head(610,'字体');right(640,'字体|渐变|粗细|描边|阴影')
 head(750,'对话框');slider(780,'不透明度',true);right(800,'已读标志|等待输入标志');left(840,'角色立绘已在画面中时隐藏其头像|显示剧情 CG 时使用简洁对话框')
 head(890,'文字颜色');left(1220,'所有文字均使用「其他角色」的文字颜色',196,605);save()
 await open('configmenu03');head(70,'音量')
 right(100,'总音量|背景音乐|音效|语音|循环语音|系统音效|系统语音',156,59,164,211)
 left(240,'播放语音时降低背景音乐音量|播放语音时降低音效音量')
 head(290,'语音');right(320,'播放速度',156,90,165,201);left(340,'保持当前语音，直到下一句语音开始播放');save()
 await open('configmenu04')
 head(70,'键盘');head(190,'手柄');head(310,'快捷键');head(490,'功能分配')
 for(let y of [100,220])right(y,'A 键|B 键|C 键|D 键',296,211,110,200)
 right(340,'临时隐藏|高速模式|截图|切换显示模式|存档菜单|读档菜单|设置菜单',296,140,90,135)
 right(520,'鼠标右键|鼠标中键|B 键|C 键|Ctrl 键|Shift 键');save()
 await open('configmenubutton')
 const opts=['窗口|全屏|低速|高速|系统|使用|跳过全部|停止','不使用|显示|隐藏|全部文字|仅限已读|启用|虚拟全屏|不停','禁用|偏暗|明亮|普通|正常显示|立即显示|弱','关闭窗口|自动播放|跳过已读|确认|不确认|默认|强']
 for(let k of [0,100])opts.forEach((r,i)=>r.split('|').forEach((t,j)=>{
 let x=j*80,y=k+i*20;g.clearRect(x,y,80,20);g.drawImage(im,720,y,80,20,x,y,80,20);tx(t,x+40,y+10,13,73,ink,white,0)}))
 save()
 await open('voicebutton')
 let names='百代 一子 京 由纪江 克丽丝 真与 千花 梅子 翔一 岳人 卓也 忠胜 育郎 杰 满 巨人 弗兰克 英雄 安昙 准 冬马 小雪 库奇 铁心 丽子 亚巳 辰子 龙兵 天使 马尔吉特 羽黑 店长 露 心 历史教师 总理 扬羽 伊予 释迦堂 小杉 弓子 小十郎 燕 纹白 休姆 克劳迪奥 久信 斯泰茜 李 京极 林冲 史进 杨志 义经 弁庆 与一 清楚 鲤 马普尔 局 沙也佳 景清 咲 骨法部主将 石田 岛 焰 长宗我部 毛利 尼子 钵屋 宇喜多 大村 龙造寺 其他（男） 其他（女） ？？？ 大佐 大成 锅岛 文太 鱼沼 风魔长老 公孙胜 库奇２ 库奇３ 库奇４ ＩＳ 帝 津轻 卓兹玛 百足 希拉 米沙戈 多明格斯 天衣 晴 公孙胜 武松 史文恭 旭 幽斋 菲涅 丽莎 齐格露恩 科西玛 特尔玛'.split(' ')
 if(names.length!==107)throw Error(names.length)
 names.forEach((t,i)=>{for(let k of [0,20]){
 let x=i%7*100,y=Math.floor(i/7)*40+k;stripe(x+2,y+1,87,17,205,5,k+1)
 tx(t,x+45,y+9.5,14,84,k?'#efefed':white,k?'#554f45':'#735927',1.8,'Ya','center',1.5)}});save()
 await open('quickconfig')
 ;['显示模式','快进范围','文字显示速度','窗口不透明度','语音播放速度','总音量'].forEach((t,i)=>{
 let y=18+i*40;stripe(32,y-10,155,20,33,6);tx(t,110,y,15,154,white,gold,1.7,'Kai','center',2)})
 for(let y of [119,159]){for(let x of [32,189]){stripe(x-15,y-8,30,16,47,30,30);tx(y==119?(x<50?'慢':'快'):(x<50?'淡':'浓'),x,y,13,29)}}
 stripe(50,251,146,19,24,20);tx('隐藏此面板',56,260,13,142,ink,white,2,'Ya','left')
 let optsbg=await loadImage(src+'configmenubutton.png');for(let y of [300,320])['全屏','虚拟全屏','窗口'].forEach((t,i)=>{let x=20+60*i;g.clearRect(x,y,60,20);g.drawImage(optsbg,720,y==300?0:100,80,20,x,y,60,20);tx(t,x+30,y+10,12,52,ink,white,0)})
 save()
}
async function prompts(){
 let prompts='要保存游戏吗？|要读取存档吗？|要移动存档吗？|要删除存档吗？|要恢复默认设置吗？|要跳至上一个选项吗？|要快进至下一个选项吗？|要快速跳转吗？|要返回标题画面吗？|要退出游戏吗？'.split('|')
 for(let i=0;i<10;i++){
 await open('checkwindow'+String(i+1).padStart(2,'0'))
 erase(23,19,404,400,412,29);erase(180,97,413,26,171,23)
 tx(prompts[i],33,19,21,365,ink,white,3,'Ya','left')
 tx('下次不再询问',199,97,16,197,white,gold,2.6,'Ya','left',1);save()
 }
 await open('checkwindowbutton')
 for(let x of [0,215]){erase(x+45,22,x+176,8,37,41);tx(x?'否':'是',x+107,22,32,160,'#5c4936',white,4,'Ya','center',1)}
 save()
 await open('charastring');stripe(12,3,434,22,17,17);tx('请选择要攻略的角色。',229,14,21,420,'#282423',white,1.5,'Kai');save()
 await open('exitmessage',false);tx('说好了，下次再见哦——',155,12,22,304,'#c1ffff','#081924',1.6);save()
 for(let [n,x1,x2] of [['automodebar',113,322],['slideshowbar',193,402]]){
 await open(n);for(let x of [x1,x2]){stripe(x-8,6,17,18,x+9,1);tx(x==x1?'慢':'快',x,15,14,16,'#46392d',white,1)}save()}
 await open('enquete');stripe(5,3,143,21,5,2);tx('在线问卷',77,13,16,136,white,'#433787',3);save()
 await open('loading');g.fillStyle='black';g.fillRect(36,0,145,85);g.fillRect(115,66,105,19)
 tx('认真和我',96,19,31,116,'#f22136','#ffe6e8',2.6,'Brush')
 tx('谈恋爱！',97,50,32,113,'#f22136','#ffe6e8',2.6,'Brush')
 tx('A',160,38,42,39,'#ff7c20',white,3,'Ya')
 tx('正在加载…',164,75,16,100,'#b7f5ff','#182939',1);save()
 await open('nodata');g.fillStyle='#636363';g.beginPath();g.roundRect(9,20,126,70,18);g.fill()
 tx('暂无存档',72,53,26,118,'#fff','#333',3,'Kai');save()
 await open('visual_mode')
 for(let x=105;x<691;x+=89)stripe(x,148,89,309,9,89)
 g.save();g.translate(377,297);g.rotate(-.09)
 tx('认真和我',-52,-58,116,384,'#685f50','#ede4cd',3,'Brush','center',3)
 tx('谈恋爱！',-42,55,117,367,'#685f50','#ede4cd',3,'Brush','center',3)
 tx('A',215,10,196,147,'#685f50','#ede4cd',4,'Ya','center',3)
 g.restore();save()
}
