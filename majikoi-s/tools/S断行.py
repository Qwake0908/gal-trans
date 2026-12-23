"""游戏脚本排版。仅在完整中文中插入引擎的 @n，保留 YAML 与对照页原句。"""
import re
from collections import Counter
from itertools import combinations

def voice(t):
 return re.findall(r'@v[0-9a-zA-Z_]+',t)



# 这一版文本框每行容纳 27 字，带开引号的下一行缩进一个字。
# 沿用日文脚本最多三行的约束。现成 @n、变字号段、等待和续接分别处理。
CAP=27
HEAD='，。？！、：；～…—♪）」』》”’】％.,!?）　'
OPEN='「『（《“‘【'
END='。！？；!?'
EDGE='，、：～…—♪,'
NEXT=('不过','可是','而且','如果','要是','所以','况且','何况','毕竟','没想到','一想到','也就是说','话虽如此',
      '不然','否则','其实','难道','难怪','简直','要不然','就算','只要','即使','无论','到底','果然','因为',
      '看来','说起来','说到底','总之','也许','好像','可惜','现在','今天','这次','最后','这下','接下来',
      '还以为','结果','反正','当然','既然','根本','真的','已经','我们','你们','大家','那就','我就','我也',
      '怎么','为什么','一定','还是','绝对','能不能','该不会','倒不如','好歹','居然','完全','偏偏','可不是',
      '要知道','原本','本来','居然','从来','真是','总算','可是','甚至','于是','突然','然后','万一','而是')
# 单独指定讲解、诗句等处的节奏。每个短语必须在原句中出现，若以后改稿则自动重新断行。
MANUAL={
    21212:('啊'*14,),
    22950:('啊'*11,),
    45962:('呀'+'啊'*20,),
    62406:('马普尔小姐　','救出人质　'),
    65805:('欧拉'*8,),
    69625:('ｂｅａｕｔｙ　',),
    70046:('虾名恭范　','川田清贵　'),
    70047:('东田直子　','ＳＴＵＤＩＯ　'),
    22081:('对我来说嘛，','报复　'),
    68105:('二人组！','来介绍，'),
    47798:('有劲儿吗？','松饼，'),
    16148:('不相上下。','打不过她。'),
    68808:('打好关系，',),
    68810:('的续作。',),
    68811:('回顾一下，','先玩玩前作。'),
    4847:('不知道？','居此间。'),
    3367:('田野蘑菇，',),
    3369:('（毫无感情）。',),
    2689:('掷一次骰子。','送他上路……'),
    42789:('怎么办呢！',),
    69124:('游戏厅了，',),
    69232:('神奈川，',),
    69683:('对吧？',),
    5626:('几道弯，',),
}

def parts(text):
    prefix=''.join(voice(text))
    assert text.startswith(prefix)
    body=text[len(prefix):]
    start=re.match(r'^@s\d{4}',body)
    if start:
        prefix+=start[0]
        body=body[len(start[0]):]
    stop=re.search(r'(?:@[tw]\d+)?@k$',body)
    suffix=stop[0] if stop else ''
    if suffix:body=body[:-len(suffix)]
    return prefix,body,suffix

def maxwidth(body):
    return CAP-1 if body.startswith('「') else CAP

def valid(body,lines):
    return (1<=len(lines)<=3 and ''.join(lines)==body and
            all(0<len(line)<=(maxwidth(body) if j else CAP)-int(j<len(lines)-1) and
                (not j or line[0] not in HEAD) and line[-1] not in OPEN for j,line in enumerate(lines)))

def choices(body):
    for p in range(4,len(body)-3):
        a,b=body[p-1],body[p]
        if b in HEAD or a in OPEN or a.isspace():continue
        if a in END:penalty=0
        elif a=='，' or a==',':penalty=10
        elif a in '：…—～♪':penalty=13
        elif a in '、':penalty=21
        elif a in '」』”’）】》' and (b in OPEN or body[p-2] in END):penalty=8
        elif b in OPEN:penalty=24
        elif body.startswith(NEXT,p) and not (a in '打说比敌赶跑拗争过' and body.startswith('不过',p)):penalty=55
        else:continue
        yield p,penalty

def layout(num,body):
    special=MANUAL.get(num)
    if special:
        result=[];p=0
        for cut in special:
            ix=body.find(cut,p)
            if ix<0:break
            j=ix+len(cut)
            result.append(body[p:j]);p=j
        else:
            result.append(body[p:])
            if valid(body,result):return result
    if len(body)<=CAP:return [body]
    best,answer=10**9,None
    cuts=list(choices(body))
    for cnt in (1,2):
        if len(body)>CAP+cnt*maxwidth(body):continue
        avg=len(body)/(cnt+1)
        for combo in combinations(cuts,cnt):
            locations=[0]+[v[0] for v in combo]+[len(body)]
            pieces=[body[i:j] for i,j in zip(locations,locations[1:])]
            if not valid(body,pieces):continue
            sizes=[len(z) for z in pieces]
            if min(sizes)<4:continue
            penalty=sum(v[1] for v in combo)+45*(cnt-1)
            penalty+=sum((z-avg)**2 for z in sizes)/7+max(0,7-min(sizes))*4
            if sizes[-1]>sizes[0]:penalty+=1
            if penalty<best:best,answer=penalty,pieces
    return answer

def arrange(rows):
    changed={}
    rest=[]
    counts=Counter()
    for row in rows:
        num,kind,text=row[0],row[4],row[8]
        if kind not in ('台词','叙述') and num!=69124:continue
        prefix,body,suffix=parts(text)
        if '@' in body or (len(body)<=CAP and num not in MANUAL):continue
        pieces=layout(num,body)
        if not pieces:
            rest.append(num)
            continue
        if len(pieces)==1:continue
        assert valid(body,pieces) and '@n' not in text
        final=prefix+'@n'.join(pieces)+suffix
        assert final.replace('@n','')==text
        changed[num]=final
        counts[len(pieces)]+=1
    return changed,{'新增断行条目':len(changed),'两行':counts[2],'三行':counts[3],'保留引擎折行':rest}
