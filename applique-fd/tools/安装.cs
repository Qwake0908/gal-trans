// 《黄昏的前方》中文补丁的安装和还原。只处理本作确认过的版本。
using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Reflection;
using System.Security.Cryptography;
using System.Collections.Generic;

namespace TwilightCN {
internal static class InstallCN {
    const string GameId = "e416bd3b16a249ae06eeb1cbc4b51b723e272dba56e17debda6079410a79a528";
    const string DataId = "1616384fddb29503ae341f5f75b289f3cee4233c378d8a22df480e80deb33b20";
    const string SigId  = "c7e7bc7521ee00bec3ddd46b42eefea08bc1cc58616193e55792b057683ca5db";
    const string PatchId= "5bfea54587622dc37cd06705761abdbf5b284c77f45dd837706ddf7124446853";
    const string BootId = "0f7e6017042fa3631d5b22ca4998ac2dc74dde23e968db276b413ebbd16abf31";
    const long DataBytes=533195851;
    static void Check(bool ok,string error) { if(!ok)throw new InvalidDataException(error); }
    static string Hex(byte[] data) { return BitConverter.ToString(data).Replace("-","").ToLowerInvariant(); }
    static string Digest(byte[] bytes) {using(var h=SHA256.Create())return Hex(h.ComputeHash(bytes));}
    static bool Match(string file,long size,string sha) {
        var f=new FileInfo(file);
        if(!f.Exists || f.Length!=size || (f.Attributes&FileAttributes.ReparsePoint)!=0)return false;
        using(var h=SHA256.Create())using(var s=File.OpenRead(file))return Hex(h.ComputeHash(s))==sha;
    }
    static string Local(string root,string path) {
        string full=Path.GetFullPath(Path.Combine(root,path.Replace('/',Path.DirectorySeparatorChar)));
        string allowed=Path.GetFullPath(root).TrimEnd('\\')+"\\";
        Check(full.StartsWith(allowed,StringComparison.OrdinalIgnoreCase),"补丁文件路径不正确。");
        string part=allowed;
        foreach(string p in full.Substring(allowed.Length).Split('\\')){
            Check(p!="" && p.IndexOf(':')<0 && p!="." && p!="..","补丁文件名有误。");
            part=Path.Combine(part,p);
            if(File.Exists(part)||Directory.Exists(part))
                Check((File.GetAttributes(part)&FileAttributes.ReparsePoint)==0,"检测到链接，已保留原处文件。\r\n"+part);
        }
        return full;
    }
    static void WriteNew(string file,byte[] data) {
        using(var f=new FileStream(file,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            f.Write(data,0,data.Length);f.Flush(true);
        }
    }
    static bool Vacant(string path) {return !File.Exists(path)&&!Directory.Exists(path);}
    static bool Same(string file,byte[] data) {return Match(file,data.Length,Digest(data));}
    static Dictionary<string,byte[]> Unpack() {
        var items=new Dictionary<string,byte[]>(StringComparer.OrdinalIgnoreCase);
        int scripts=0;
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("Twilight.modding"))
        using(var z=new ZipArchive(stream,ZipArchiveMode.Read,false,Encoding.UTF8)){
            foreach(var e in z.Entries){
                string name=e.FullName;
                Check(e.Length>0&&e.Length<4000000 && name.IndexOf('\\')<0 && name.IndexOf("..",StringComparison.Ordinal)<0 &&
                      (name=="runtime.xp3"||name=="video/Storages.tjs"||name.StartsWith("TwilightCN/",StringComparison.Ordinal)),
                      "中文包中的文件路径或长度有误。");
                byte[] raw;
                using(var buf=new MemoryStream())using(var src=e.Open()) {
                    src.CopyTo(buf);raw=buf.ToArray();
                }
                Check(raw.Length==e.Length,"未能读取完整的中文包。");
                if(name.StartsWith("TwilightCN/",StringComparison.Ordinal)&&name.LastIndexOf('/')==10&&
                     name.EndsWith(".txt",StringComparison.OrdinalIgnoreCase))scripts++;
                items.Add(name,raw);
            }
        }
        Check(scripts==107 && items.ContainsKey("video/Storages.tjs") && items.ContainsKey("TwilightCN/Language.tjs")
            && items.ContainsKey("TwilightCN/総合プロローグ.txt") && items.ContainsKey("TwilightCN/After_08.txt")
            && items.ContainsKey("runtime.xp3")&&Digest(items["runtime.xp3"])==BootId,"中文启动包不完整。");
        return items;
    }
    static void PrepareText(string root,Dictionary<string,byte[]> items) {
        var pending=new List<string>();
        foreach(var item in items){
            if(item.Key=="runtime.xp3")continue;
            string target=Local(root,item.Key);
            if(Vacant(target)){ pending.Add(item.Key); continue; }
            Check(Same(target,item.Value),"游戏目录里已有不同版本的文件，未覆盖。\r\n"+target);
        }
        foreach(string name in pending){
            string target=Local(root,name);
            string dir=Path.GetDirectoryName(target);
            Directory.CreateDirectory(dir);
            string pendingFile=Path.Combine(dir,".cn-"+Guid.NewGuid().ToString("N")+".tmp");
            try{
                WriteNew(pendingFile,items[name]);
                Check(Same(pendingFile,items[name]),"中文文件写入校验失败。");
                File.Move(pendingFile,target);
            }finally{ if(File.Exists(pendingFile))File.Delete(pendingFile); }
        }
    }
    // 安装成功时，原主包和随附文件始终原样成对保留。重复运行不做第二次切换。
    internal static void Prepare(string root,bool restore) {
        string data=Local(root,"data.xp3"), backup=Local(root,"data_ori.xp3");
        string sig=Local(root,"data.xp3.sig"), oldsig=Local(root,"data_ori.xp3.sig");
        bool installed=Match(data,27990,BootId);
        if(!restore) {
            var pathEncoding=Encoding.GetEncoding(932);
            Check(String.Equals(pathEncoding.GetString(pathEncoding.GetBytes(root)),root,StringComparison.Ordinal),
                "旧版游戏无法识别所在路径中的部分字符。请把游戏文件夹放在仅含英文、数字或日文编码可表示字符的路径，再运行中文启动器。");
            Check(Match(Local(root,"appliquefd.exe"),3542016,GameId)&&Match(Local(root,"patch.xp3"),846380,PatchId),
                "仅适用于《黄昏的前方 ～面向明天～》2016 版部分汉化，游戏程序或原有 patch.xp3 与适配版本不符。");
            Local(root,"savedata"); Local(root,"appliquefd.exe.manifest");
        }
        if(installed) {
            Check(new FileInfo(backup).Exists && new FileInfo(backup).Length==DataBytes && Match(oldsig,212,SigId)&&Vacant(sig),
                "没有找到配套的原版主包，或文件与安装时不一致。请保留 data_ori.xp3 及其 .sig 文件。");
        } else {
            Check(Match(data,DataBytes,DataId),"data.xp3 与适配版本不符。原有文件已保留。");
            Check(Vacant(backup),"游戏目录已有 data_ori.xp3。为保留已有备份，本次未切换主包。");
            // 上次断电若刚好发生在两个改名动作之间，先配回原主包的随附文件。
            if(Vacant(sig) && Match(oldsig,212,SigId))File.Move(oldsig,sig);
            Check(Match(sig,212,SigId)&&Vacant(oldsig),"找不到原游戏的配套 .sig 文件，或已有同名备份。");
        }
        var items=Unpack();
        if(restore) {
            if(!installed)return;
            string script=Local(root,"video/Storages.tjs");
            Check(Match(backup,DataBytes,DataId),"原版备份完整性检查失败，未还原。");
            File.Replace(backup,data,null);
            File.Move(oldsig,sig);
            if(Same(script,items["video/Storages.tjs"]))File.Delete(script);
            // 只有手动运行还原时才清掉内容与内嵌包逐字相同的译文文件，玩家编辑过的留在原位。
            foreach(var entry in items) {
                if(!entry.Key.StartsWith("TwilightCN/",StringComparison.Ordinal))continue;
                string file=Local(root,entry.Key);
                if(Same(file,entry.Value))File.Delete(file);
            }
            return;
        }
        PrepareText(root,items);
        if(installed)return;
        string tmp=Path.Combine(root,".twilight-"+Guid.NewGuid().ToString("N")+".tmp");
        try {
            WriteNew(tmp,items["runtime.xp3"]);
            Check(Match(tmp,27990,BootId),"启动包校验失败。");
            Check(Vacant(backup)&&Vacant(oldsig),"同名备份刚刚出现，未切换主包。");
            File.Move(sig,oldsig);
            try {
                File.Replace(tmp,data,backup);
            } catch {
                if(Vacant(sig)&&File.Exists(oldsig)&&Match(data,DataBytes,DataId))File.Move(oldsig,sig);
                throw;
            }
            Check(Match(data,27990,BootId)&&Match(backup,DataBytes,DataId),"未能确认主包切换结果，请保留原版备份。");
        } finally {if(File.Exists(tmp))File.Delete(tmp);}
    }
}
}
