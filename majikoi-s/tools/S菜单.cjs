const {chromium}=require('playwright'),path=require('node:path'),{pathToFileURL}=require('node:url'),fs=require('node:fs')
process.chdir(__dirname)
const dir='../build/ui/', T=JSON.parse(fs.readFileSync(dir+'table.json','utf8'))
fs.mkdirSync(dir+'new',{recursive:true})
fs.writeFileSync(dir+'index.html','<!doctype html><meta charset="utf-8">')
;(async()=>{
const ctx=await chromium.launchPersistentContext(path.resolve(dir+'browser'),{headless:true,timeout:18000,executablePath:process.env.CHROME_PATH||'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',args:['--allow-file-access-from-files','--disable-background-networking','--disable-component-update','--disable-crash-reporter','--no-first-run'],offline:true})
try{
const page=ctx.pages()[0]
await page.goto(pathToFileURL(path.resolve(dir+'index.html')).href)
const data=await page.evaluate(async ({T,mode,names,labels})=>{
const images={},out={},manifest={}
const get=async n=>{if(!images[n]){const a=new Image();a.src=(n==='标题'?'':'src/')+n+'.png';await a.decode();images[n]=a}return images[n]}
function canvas(w,h){let a=document.createElement('canvas');a.width=w;a.height=h;return a}
function save(k,a){out[k]=a.toDataURL('image/png').split(',')[1]}
if(mode==='sheet'){
 for(const [key,pat,cols,w,h] of [['短剧',/^kakeai\d{3}$/,4,290,29],['路线',/^future_\d/,4,215,45],['影片',/^movie\d{2}$/,4,200,26],['其他',/^bar_/,5,165,45]]){
 let list=names.filter(n=>pat.test(n)).sort(),c=canvas(cols*w,Math.ceil(list.length/cols)*h),a=c.getContext('2d')
 for(const [i,n] of list.entries()){let b=await get(n),y=key==='影片'?111:0;a.drawImage(b,0,y,b.width,b.height-y,i%cols*w,Math.floor(i/cols)*h,Math.min(w,b.width),Math.min(h,b.height-y))}
 save(key,c)
 }
 return {out}
}

const S=3,navy='#143774',blue='#0764bd',white='#fff',ink='#13245a',ya='Microsoft YaHei',kai='KaiTi',brush='STXingkai'
let c,a,w,h,n,b,seed=51
function random(){seed=(seed*16807)%2147483647;return seed/2147483647}
async function ui(name,base=false){
 n=name;b=await get(n);w=b.width;h=b.height;c=canvas(w*S,h*S);a=c.getContext('2d')
 a.scale(S,S);a.lineJoin='round';a.imageSmoothingEnabled=false;manifest[n]=[]
 if(base)a.drawImage(b,0,0)
}
function finish(){
 let z=canvas(w,h),ctx=z.getContext('2d');ctx.imageSmoothingQuality='high';ctx.drawImage(c,0,0,w,h);save(n,z);c.width=1;c.height=1
}
const grad=(y,v,...colors)=>{let g=a.createLinearGradient(0,y,0,y+v);colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));return g}
function box(x,y,width,height,col,r=0){
 a.fillStyle=col;a.beginPath();a.roundRect(x,y,width,height,r);a.fill()
}
function text(str,x,y,size,max,fill=navy,stroke=white,lw=2.6,font=ya,align='center',weight=700){
 if(!str||!Number.isFinite(x+y+size+max))throw Error(n+': '+str)
 a.save();a.font=weight+' '+size+'px "'+font+'","Microsoft YaHei"';a.textAlign=align
 const m=a.measureText(str),width=Math.min(max,m.width),dy=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2
 let left=x-(align==='center'?width/2:align==='right'?width:0)
 if(left<-.1||left+width>w+.1||y-size*.5<-.1||y+size*.5>h+.1)throw Error('overflow '+n+' '+str)
 if(stroke){a.strokeStyle=stroke;a.lineWidth=lw;a.strokeText(str,x,y+dy,max)}
 a.fillStyle=fill;a.fillText(str,x,y+dy,max);a.restore()
 manifest[n].push([str,x,y,size,max,+Math.min(1,max/m.width).toFixed(2)])
}
function heading(str,x,y,size,width){
 a.save();a.shadowColor='#16347c99';a.shadowBlur=2*S;a.shadowOffsetY=S*1.8
 text(str,x,y,size,width,grad(y-size*.4,size,white,'#edffff','#85dcff'),blue,3.2,kai)
 a.restore()
}
function label(str,x,y,size=14,max=280,align='center'){text(str,x,y,size,max,navy,white,2.3,ya,align)}
function key(x,y,W,H,str,size=16,type=0){
 const edge=type===2?'#55533e':'#4d3f20',col=type===1?'#8b1c29':type===2?'#62636a':navy
 box(x+.5,y+.5,W-1,H-1,edge,4)
 box(x+1.5,y+1.5,W-3,H-3,grad(y,H,'#fffdec','#b49757','#fffde5'),3)
 box(x+3,y+2.6,W-6,H-5.5,grad(y,H,...(type===1?['#ffe4df','#f9aca7','#ffdcdc']:type===2?['#ddd','#aaa','#e5e5e5']:['#f4fdff','#c4e5ff','#92c4f1','#edfaff'])),2.4)
 box(x+5,y+4,W-10,1,'#ffffffbb')
 text(str,x+W/2,y+H/2,size,W-11,col,white,2.7)
}
function mini(x,y,W,str,style=0,H=18){
 const fill=[['#3eaff6','#1177c6','#449ee0'],['#103567','#1864a3','#349adc'],['#1c2c49','#646e81','#818b9a']][style]
 box(x,y,W,H,'#10294a',2.3);box(x+.7,y+.6,W-1.4,H-1.4,grad(y,H,...fill),2)
 box(x+1.6,y+1,W-3.2,.8,'#ffffffaa')
 text(str,x+W/2,y+H/2-.2,13.6,W-5,white,style===2?'#14192c':'#104781',1.25,ya,'center',600)
}
const digits=(i,k=2)=>String(i).padStart(k,'0')
for(const [i,str] of labels.title.entries()){
 await ui('titlemenu_'+i)
 a.shadowColor='#0a103eb0';a.shadowOffsetY=S*2;a.shadowBlur=1.5*S
 text(str,120,21,32,220,'#172858',white,6.4,kai)
 a.shadowBlur=0;a.shadowOffsetY=0
 text(str,120,21,32,220,grad(8,26,white,'#edf7ff','#96a7ff','#6b79cf'),'#1a2559',3.65,kai)
 finish()
}
for(const [file,arr] of Object.entries({titlebar:['存档','读档','环境设置','CG鉴赏','音乐鉴赏','场景回想','剧情回顾','影片鉴赏','角色小剧场'],movie:['影片鉴赏'],kakeai:['角色小剧场']})){
 await ui(file)
 arr.forEach((t,i)=>{key(0,i*35,280,35,'　',12);heading(t,140,17+i*35,24,248)})
 finish()
}
for(const [name,str,x0,W,sz] of [
 ['tabbarbutton','系统 文本 声音 按键',0,100,16],['systembarbutton','标题 退出 返回',0,80,16],
 ['extramodebarbutton','CG鉴赏 音乐鉴赏 场景回想 剧情回顾 角色模式',0,80,14],
 ['controlbarbutton','存档 读档 设置',340,80,16],['back','返回',0,80,16],['soundbarbutton','返回',200,80,16]]){
 await ui(name,true)
 str.split(' ').forEach((t,i)=>{a.clearRect(x0+W*i,0,W,30);key(x0+W*i,0,W,30,t,sz)
 if(name==='extramodebarbutton'){a.clearRect(W*i,30,W,30);key(W*i,30,W,30,t,sz,2)}})
 if(name==='tabbarbutton'){
 a.clearRect(320,30,80,30);key(320,30,80,30,'自动',16)
 a.clearRect(0,60,160,30);key(0,60,160,30,'恢复默认设置',16)
 for(let i=0;i<3;i++)for(let j=0;j<2;j++){a.clearRect(80*i,90+j*30,80,30);key(80*i,90+j*30,80,30,['移动','删除','编辑'][i],16,1-j)}
 }
 finish()
}
await ui('enquete');key(0,0,w,h,'在线问卷',16);finish()
await ui('birthday_ok');key(0,0,w,h,'确定',20);finish()
await ui('exitmessage');text('说好了，下次再见哦！',159,14,20,300,'#c8feff','#073454',2,kai);finish()
await ui('timegauge',true)
for(let i=0;i<2;i++){box(4,3+20*i,57,12,'#cee4f8');label(i?'自动':'语音',32,9+20*i,10,52)}
finish()
await ui('savemenuno',true);a.clearRect(196,0,24,12);text('自动',208,6,10.6,24,'#964700',null);finish()
await ui('voicebutton')
labels.voice.forEach((v,i)=>{for(let j=0;j<2;j++)mini(i%7*100+1,Math.floor(i/7)*40+j*20+1,90,v,j?2:0)})
finish()
await ui('configmenubutton',true)
const bt=['窗口 全屏 低速 高速 系统 使用 全文快进 停止','不使用 显示 隐藏 全文 仅已读 启用 等比全屏 不停止','禁用 偏暗 偏亮 标准 逐字显示 立即显示 弱','隐藏窗口 自动播放 已读快进 确认 不确认 默认 强']
for(let j of [0,1]){
 a.clearRect(0,j*100,640,80)
 bt.forEach((row,r)=>row.split(' ').forEach((v,i)=>mini(i*80+1,j*100+r*20+1,78,v,j)))
}
finish()
const checks=['要保存游戏进度吗？','要读取存档吗？','要移动存档吗？','要删除存档吗？','要恢复默认设置吗？','要跳到上一处选择吗？','要跳到下一处选择吗？','要快速跳转吗？','要返回标题画面吗？','要退出游戏吗？','确定要继续吗？']
for(let [i,q] of checks.entries()){
 await ui('checkwindow'+digits(i+1),true)
 box(32,1,396,34,grad(1,34,'#f1f9ff','#e2f2ff'))
 label(q,40,17,19,385,'left')
 if(i!==10){box(182,85,242,25,'#326da7',5);text('下次不再询问',303,98,17,226,white,ink,2.7)}
 finish()
}
for(const [file,t] of [['checkwindow_yes','确定'],['checkwindow_no','取消'],['checkwindowbutton','确定']]){
 await ui(file,true);a.clearRect(0,0,w,43)
 for(let i=0;i<(w>220?2:1);i++){let x=i*215;box(x+1,1,212,42,grad(0,43,'#3157b7','#172483','#29439f'),3);text(i?'取消':t,x+107,21.5,26,170,white,'#121d63',2.6)}
 finish()
}

function paper(x,y,W,H){
 a.save();a.beginPath();a.rect(x,y,W,H);a.clip();a.translate(x,y)
 box(0,0,W,H,'#3185c1');box(2,2,W-4,H-4,'#87ceff')
 box(4,4,W-8,H-8,grad(0,H,'#f1f9ff','#addcff','#cbeaff','#8dcaf0'))
 for(let side=0;side<2;side++){
 a.save()
 if(side){a.translate(W,H);a.rotate(Math.PI)}
 let g=a.createLinearGradient(0,0,W*.48,0)
 g.addColorStop(0,'#2886cd66');g.addColorStop(1,'#3285bd00')
 box(4,4,W*.5,H-8,g)
 a.strokeStyle='#f9fdff4d'
 for(let i=0;i<3;i++)for(let j=0;j<9;j++){
 const X=i*72+15,Y=H-30-(j+i%2*.5)*83
 a.globalAlpha=(1-i*.25)*(1-j*.11)
 for(let k of [24,30,36,43]){
 a.beginPath()
 for(let l=0;l<=6;l++)a.lineTo(X+k*Math.cos(l*Math.PI/3),Y+k*Math.sin(l*Math.PI/3))
 a.lineWidth=k===24?4:1.5;a.stroke()
 }
 for(let l=0;l<5;l++){a.fillStyle='#ffffff45';a.beginPath();a.arc(X+10*Math.cos(1.26*l),Y+10*Math.sin(1.26*l),7,0,6.29);a.fill()}
 }
 a.restore()
 }
 a.restore()
}
function band(y,title){
 a.save();a.shadowColor='#08234866';a.shadowBlur=5*S;a.shadowOffsetY=4*S
 let g=a.createLinearGradient(50,0,767,0)
 ;[[0,'#16186800'],[.07,'#192264'],[.72,'#171e67'],[1,'#19287100']].forEach(([p,v])=>g.addColorStop(p,v))
 box(48,y-13,718,26,g)
 a.shadowBlur=0;a.shadowOffsetY=0
 for(let i=0;i<90;i++){
 let m=y+(random()-.5)*32
 a.beginPath();a.moveTo(49+random()*40,m);a.lineTo(764-random()*60,m-3+random()*5);a.strokeStyle=g;a.globalAlpha=.2+random()*.6;a.lineWidth=random()*1.7;a.stroke()
 }
 a.restore()
 text(title,109,y,25,570,white,'#0970c4',3.8,kai,'left')
}
function row(y){box(57,y+9,655,.75,'#ffffffa5')}
function lines(y,str,x=296,align='right',max=265){
 str.split(' ').forEach((t,i)=>{row(y+i*20);label(t,x,y+i*20,14.3,max,align)})
}
function list(y,str){lines(y,str,229,'left',493)}
function slider(y,title,l='慢',r='快',x=205){
 row(y);label(title,x,y,14,180,'right');label(l,246,y,14,36,'right');label(r,634,y,14,44,'left')
 a.drawImage(images.configmenu03,254,94,373,12,254,y-6,373,12)
}
function slot(x,y,W,H=20){
 box(x-1,y-H/2-1,W+2,H+2,'#365981',4)
 box(x,y-H/2,W,H,grad(y-H/2,H,'#a6d1ee','#75abd6','#81b7e0','#b6defc'),3)
}
await get('configmenu03')
for(let j of [1,2,3,4]){
 await ui('configmenu0'+j);paper(0,0,w,h)
 a.save();a.transform(1,0,-.16,1,0,0);heading(['','系统设置','文本设置','声音设置','按键设置'][j],126,28,39,213);a.restore()
 if(j===1){
 band(71,'功能与显示');lines(100,'显示模式 启动时自动读档 快速存档面板 快捷设置面板 最新存档标记 简要帮助 提示信息 语音播放进度 自动播放等待时间 显示曲名 加载提示 退出时播放小剧场')
 band(371,'运行方式');list(400,'窗口失去焦点时继续运行 窗口失去焦点时继续播放声音 全屏时将鼠标指针限制在游戏画面内 全屏时切换到其他窗口则自动最小化 最小化时收起到系统托盘 阻止屏幕保护程序和节能模式启动 使用平滑缩放保存存档缩略图')
 band(572,'鼠标');lines(610,'鼠标指针');lines(650,'滚轮速度');list(670,'不使用鼠标时隐藏指针')
 band(720,'菜单背景');a.drawImage(b,154,741,473,18,154,741,473,18)
 slider(770,'不透明度','低','高');slider(790,'扫描线','淡','浓')
 band(840,'动画速度');['画面','角色立绘','对话框','菜单'].forEach((v,i)=>slider(870+i*20,v))
 band(980,'操作确认');lines(1010,'存档 读档 快速存档 快速读档 移动存档 删除存档 恢复默认设置 跳到上一处选择 跳到下一处选择 快速跳转 返回标题画面 退出游戏')
 band(1280,'自动存档');lines(1310,'出现选项时 读档前 覆盖存档前')
 }else if(j===2){
 band(71,'文字显示');slider(100,'文字速度');lines(120,'快进范围 标点停顿 下划线')
 list(180,'按住鼠标左键或手柄A键一段时间后，仅跳过文字 文字显示过程中按鼠标左键或手柄A键，直接显示下一句 已读文本以最快速度显示 自动跳过已读文本')
 slot(30,272,710,34)
 band(310,'自动播放');slider(340,'自动播放速度');list(360,'遇到选项时停止自动播放 不等待语音播放完毕 播放语音时隐藏对话框')
 band(430,'快进');slider(460,'快进速度');list(480,'遇到选项时停止快进 快进时不播放语音')
 band(531,'跳到下一处选择');lines(560,'遇到未读文本时 遇到片头或片尾时')
 band(610,'字体');lines(640,'字体 渐变 加粗 描边 阴影');slot(340,640,260)
 band(750,'对话框');slider(780,'不透明度','低','高');lines(800,'已读标记 等待输入标记');list(840,'显示剧情CG时使用简洁对话框')
 band(870,'文字颜色');a.drawImage(b,25,888,602,244,25,888,602,244)
 label('所有文字统一使用「其他角色」的文字颜色',193,1141,14,525,'left')
 }else if(j===3){
 band(71,'音量');['总音量','背景音乐','音效','语音','循环语音','系统音效','系统语音'].forEach((v,i)=>slider(100+20*i,v,'小','大',156))
 list(240,'播放语音时降低背景音乐音量 播放语音时降低音效音量')
 band(290,'语音');slider(320,'播放速度','×1.0','×3.0',156);list(340,'播放下一句语音前，不打断当前语音')
 }else{
 band(71,'键盘');band(190,'手柄');band(310,'快捷键');band(490,'功能分配')
 for(let [y,str] of [[100,'A键 B键 C键 D键'],[220,'A键 B键 C键 D键'],[340,'紧急隐藏 高速模式 截图 切换显示模式 存档菜单 读档菜单 设置菜单']]){
 lines(y,str,293);str.split(' ').forEach((v,i)=>slot(310,y+i*20,260,19))
 }
 lines(520,'鼠标右键 鼠标中键 B键 C键 Ctrl键 Shift键',293)
 }
 finish()
}
await ui('quickconfig',true)
paper(0,0,220,280)
;['显示模式','快进范围','文字速度','对话框不透明度','语音播放速度','总音量'].forEach((v,i)=>{
 let y=18+i*40;box(27,y-10,166,21,'#1c628fce',2);text(v,110,y,14,153,white,ink,2)
 if(i>=2){a.drawImage(b,43,y+16,134,11,43,y+16,134,11);let l=['慢','低','×1.0','小'][i-2],r=['快','高','×3.0','大'][i-2];label(l,23,y+22,12,35);label(r,195,y+22,12,35)}
})
label('不再显示此面板',120,260,13,154)
a.clearRect(0,300,220,40)
for(let j=0;j<2;j++)['全屏','等比全屏','窗口'].forEach((v,i)=>mini(21+60*i,301+20*j,58,v,j))
finish()

function item(t,x,y,W,sz=21,pink=false){
 text(t,x,y,sz,W,pink?'#d2286b':grad(y-9,19,'#16235c','#0278ba','#1e195f'),white,3)
}
for(let k of ['eventname','bgmname','playbgmname']){
 await ui(k)
 let data=k==='eventname'?labels.event:T.songs
 data.forEach((str,i)=>{
 const [l,t,r,d]=T[k][i].slice(7)
 a.save();a.beginPath();a.rect(l,t,r-l,d-t);a.clip()
 item(str,(l+r)/2,(t+d)/2,r-l-6,Math.min(21,d-t-5),k==='playbgmname')
 a.restore()
 })
 finish()
}
let base=await get('bgmthumbnail')
for(let [i,t] of labels.short.entries()){
 await ui('kakeai'+digits(i,3));a.drawImage(base,0,0);item(t,180,17,324);finish()
}
for(let [i,t] of labels.movie.entries()){
 await ui('movie'+digits(i),true)
 a.drawImage(await get('moviexx'),0,112,196,21,0,112,196,21)
 text(t,98,122,13.6,189,white,'#15255d',2.2);finish()
}
for(let [i,t] of labels.future.entries()){
 await ui('future_'+digits(i)+(i>=9&&i<=12?'_1':''),true)
 let sub=([1,2,3,5,6].includes(i)?i===6?'后日谈＋续篇':'后日谈 S':[29,30,31,34].includes(i)?'后日谈':'')
 a.clearRect(0,34,168,7)
 a.save();a.beginPath();a.moveTo(1,34);a.lineTo(16,3);a.lineTo(166,3);a.lineTo(166,34);a.closePath();a.clip()
 box(0,3,168,31,grad(3,31,'#f0cd76','#a87121','#d7a947','#68410e'))
 a.strokeStyle='#f9da7538';a.lineWidth=2
 for(let k=0;k<18;k++){a.beginPath();a.moveTo(k*12,3);a.lineTo(k*12-16,18);a.lineTo(k*12,34);a.stroke()}
 a.restore()
 text(t,89,sub?17:18,sub?18.3:19,149,'#251909','#fff8df',3.2,kai)
 if(sub)text(sub,133,35,10.1,65,white,'#0c4caa',2.1)
 finish()
}
for(let side of ['left','right']){
 await ui('future_'+side,true)
 let x=side==='left'?104:74
 box(x-34,15,68,21,grad(15,21,'#b78027','#f7cf71','#bd8736'),3)
 text(side==='left'?'向左':'向右',x,26,19,54,'#472613','#ffd879',2,kai);finish()
}
await ui('future_base',true)
box(0,0,222,57,grad(0,57,'#fffca8','#fff7b1','#fff4aa'),[0,0,16,0])
box(0,26,228,6,'#92731c');box(0,28,228,2,'#fff6a3')
text('选择未来',108,27,44,212,grad(5,43,'#ffe172',white,'#ddac20','#fff7a6'),'#6d4e13',4,kai)
finish()
await ui('birthday_base1',true)
paper(87,65,626,470)
bandBirthday()
function bandBirthday(){
 box(97,103,606,51,grad(103,51,'#24579b00','#173573','#21467900'))
 text('输入生日',400,126,60,510,grad(100,50,'#fff9ce',white,'#fae199'),'#193664',4,kai)
 for(let x of [196,255,401,460]){a.clearRect(x,206,60,73);a.drawImage(b,x,206,60,73,x,206,60,73)}
 for(let [x,v] of [[349,'月'],[550,'日']])text(v,x,244,46,60,white,navy,4,kai)
 ;['请输入你的生日。','主角直江大和的生日已经固定。','这里要填写的是玩家本人的生日。','这个日期不会影响游戏剧情，请放心填写。'].forEach((v,i)=>label(v,400,352+38*i,i?22:25,598))
}
finish()
const logo=await get('标题')
function brand(x,y,W,H){
 a.save();a.imageSmoothingEnabled=true;a.imageSmoothingQuality='high'
 a.drawImage(logo,0,155,logo.width,410,x,y,W,H);a.restore()
}
await ui('loading')
brand(4,4,212,43);text('正在加载…',110,65,17,180,'#bceeff',ink,2,kai);finish()
await ui('nodata')
box(0,0,w,h,grad(0,h,'#7289a9','#25446b'));brand(3,22,138,31);text('暂无数据',72,76,16,128,white,ink,2.1);finish()
await ui('base0',true)
a.save()
a.beginPath();a.moveTo(0,0);a.lineTo(800,0);a.lineTo(800,133)
for(let [x,y] of [[760,128],[749,128],[745,126],[710,126],[696,126],[684,130],[653,130],[630,127],[590,125],[550,124],[520,121],[487,123],[405,127],[375,127],[355,119],[320,117],[255,129],[183,126],[136,130],[129,130],[123,108],[119,121],[74,125],[0,123]])a.lineTo(x,y)
a.closePath();a.clip()
box(0,0,800,135,grad(0,132,'#53bbf5','#6bc5fc','#deffff','#79d5ff'))
for(let j=0;j<12000;j++){box(random()*800,random()*134,1.3,1.3,'#ffffff1a')}
for(let i=0;i<180;i++){
 let x=random()*880-90,y=random()*125+25
 a.strokeStyle='#ffffff48';a.lineWidth=random()*3;a.beginPath();a.moveTo(x,y);a.quadraticCurveTo(x+20,y-20,x+120,y-50);a.stroke()
}
a.restore()
brand(9,0,782,126);finish()

return {out,manifest}
},{T,mode:process.argv[2],names:fs.readdirSync(dir+'src').filter(f=>f.endsWith('.png')).map(f=>f.slice(0,-4)),labels:fs.existsSync('S菜单文字.json')?JSON.parse(fs.readFileSync('S菜单文字.json','utf8')):{}})
for(const [k,b] of Object.entries(data.out))fs.writeFileSync(dir+(data.manifest?'new/':'')+k+'.png',Buffer.from(b,'base64'))
if(data.manifest)fs.writeFileSync(dir+'manifest.json',JSON.stringify(data.manifest,null,2))
console.log(Object.keys(data.out).length)
}finally{await ctx.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
