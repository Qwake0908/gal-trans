/* CHANGE! 本机汉化版。只处理 0x421fc4 处读出的 &编号"正文"。
   原读词函数负责推进脚本位置，所有源字节、分支、已读编号和语音都不改。 */
typedef unsigned char Byte;
typedef unsigned int U32;
typedef int (__attribute__((cdecl)) *ReadToken)(const Byte *,U32 *,Byte *,int,int,int);
#define read_token ((ReadToken)0x432e30)
#define speaker ((Byte *)0x83dc48)
#define table ((const Byte *)0x14ad000)
#define COUNT 24057u
#define CAPACITY 500000u

static U32 read32(const Byte *p)
{
    return p[0]|(U32)p[1]<<8|(U32)p[2]<<16|(U32)p[3]<<24;
}

/* 以原文本的长度和 CRC32 检查版本。编号相同但正文不同时保留原结果。 */
static U32 crc32_line(const Byte *s,U32 len)
{
    U32 v=~0u;
    for(U32 i=0;i<len;i++){
        v^=s[i];
        for(unsigned j=0;j<8;j++) v=(v>>1)^(0xedb88320u&-(v&1u));
    }
    return ~v;
}

int cn_dialogue(const Byte *script,U32 *pos,Byte *out,int d1,int d2,int end)
{
    U32 begin=*pos;
    int result=read_token(script,pos,out,d1,d2,end);
    if(result!=1 || begin<3 || begin>=CAPACITY || *pos<=begin || *pos>CAPACITY
       || script[begin-1]!='"' || script[*pos-1]!='"') return result;

    U32 k=begin-1, id=0, digits=0, scale=1;
    while(k && script[k-1]>='0' && script[k-1]<='9'){
        if(++digits>5) return result;
        id+=(script[--k]-'0')*scale;
        scale*=10;
    }
    if(!digits || !k || script[k-1]!='&' || id>=COUNT) return result;
    if(read32(table)!=0x485a4843u || read32(table+8)!=COUNT ||
       read32(table+12)!=PAYLOAD_SIZE) return result;
    const Byte *index=table+16+4*id;
    U32 a=read32(index), b=read32(index+4);
    if(a<16+4*(COUNT+1) || b>PAYLOAD_SIZE || a>=b || b-a<8) return result;
    const Byte *r=table+a;
    U32 oldlen=r[4], oldname=r[5], newname=r[6], newlen=r[7];
    if(!newlen || newname>31 || oldname>31 || (oldname==0)!=(newname==0) ||
        b-a!=8+oldname+newname+newlen || *pos-begin!=oldlen+1 ||
        out[oldlen]!=0 || crc32_line(out,oldlen)!=read32(r)) return result;

    const Byte *p=r+8;
    if(oldname){
        for(U32 i=0;i<oldname;i++) if(speaker[i]!=p[i]) return result;
        if(speaker[oldname]) return result;
        p+=oldname;
        for(U32 i=0;i<newname;i++) speaker[i]=p[i];
        speaker[newname]=0;
        p+=newname;
    }
    for(U32 i=0;i<newlen;i++) out[i]=p[i];
    out[newlen]=0;
    return result;
}
