using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Text.RegularExpressions;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Diagnostics;
using System.Threading;
using System.Security.Cryptography;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("黄昏的前方 ～面向明天～")]
[assembly: System.Reflection.AssemblyDescription("黄昏的前方 日中剧本与流程图汉化")]
[assembly: System.Reflection.AssemblyVersion("2.0.0.0")]
namespace TwilightCN {
internal static class LocalText {
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    private struct MenuInfo {
        public uint size,mask,type,state,id;
        public IntPtr subMenu,bitmapOn,bitmapOff,data;
        [MarshalAs(UnmanagedType.LPWStr)] public string text;
        public uint chars;
        public IntPtr bitmap;
    }
    [DllImport("user32.dll")] static extern IntPtr GetMenu(IntPtr window);
    [DllImport("user32.dll")] static extern IntPtr GetSubMenu(IntPtr menu, int i);
    [DllImport("user32.dll")] static extern int GetMenuItemCount(IntPtr menu);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetMenuStringW(IntPtr menu, uint i, StringBuilder s,int n,uint flags);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool SetMenuItemInfoW(IntPtr menu, uint pos,bool byPos,ref MenuInfo info);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowTextW(IntPtr w,StringBuilder s,int n);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool SetWindowTextW(IntPtr w,string s);
    [DllImport("user32.dll")] static extern bool DrawMenuBar(IntPtr w);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w,out uint pid);
    static readonly Encoding gb=Encoding.GetEncoding(936,EncoderFallback.ExceptionFallback,DecoderFallback.ExceptionFallback);
    static readonly Encoding sjis=Encoding.GetEncoding(932,EncoderFallback.ExceptionFallback,DecoderFallback.ExceptionFallback);
    const string Caption="黄昏的前方 ～面向明天～";

    static string Original(string text){
        try {return sjis.GetString(gb.GetBytes(text));} catch(ArgumentException){return text;}
    }
    static readonly Dictionary<string,string> Labels=new Dictionary<string,string>(StringComparer.Ordinal) {
            // @WINDOW_MENU@
    };
    static LocalText(){
        // 引擎内部窗口控件仍以 CP932 传送部分提示。仅匹配已知的菜单和提示。
        var cp=Encoding.GetEncoding(932);
        var seen=new Dictionary<string,string>(StringComparer.Ordinal);
        var ambiguous=new HashSet<string>(StringComparer.Ordinal);
        foreach(string[] pair in NativeLabels.Rows) {
            foreach(string s in new [] {pair[0],cp.GetString(cp.GetBytes(pair[1])),pair[1]}) {
                if(String.IsNullOrEmpty(s)||s.Trim('?').Length==0)continue;
                if(seen.ContainsKey(s)&&seen[s]!=pair[1])ambiguous.Add(s);
                else seen[s]=pair[1];
            }
        }
        foreach(var entry in seen)
            if(!Labels.ContainsKey(entry.Key) && !ambiguous.Contains(entry.Key))Labels.Add(entry.Key,entry.Value);
        // 激活清单生效前后的两种菜单名称都按完整字符串匹配，避免误改玩家文本。
        foreach(var item in new List<KeyValuePair<string,string>>(Labels)) {
            try {
                string alt=gb.GetString(sjis.GetBytes(item.Key));
                if(!Labels.ContainsKey(alt))Labels.Add(alt,item.Value);
            } catch(ArgumentException) {}
        }
    }
    internal static string Label(string original) {
        string label;
        return Labels.TryGetValue(original,out label)?label:original;
    }
    internal static string Hint(string text) {
        string translated;
        if(Labels.TryGetValue(text,out translated))return translated;
        if(!Regex.IsMatch(text,@"[ぁ-んァ-ヶ]")) {
            string hint=Original(text);
            if(Regex.IsMatch(hint,@"[ぁ-んァ-ヶ]"))text=hint;
        }
        return text.Replace("上書禁止チェック","保护存档，禁止覆盖").Replace("キーでの操作は","快捷键 ");
    }
    static int Localize(IntPtr menu,int level) {
        if(menu==IntPtr.Zero || level>6)return 0;
        int count=GetMenuItemCount(menu), changed=0;
        var s=new StringBuilder(512);
        for(uint i=0;i<count;i++){
            s.Length=0;
            if(GetMenuStringW(menu,i,s,s.Capacity,0x400)>0){
                string old=s.ToString();
                string translated=Label(old);

                if(translated!=old){
                    MenuInfo mi=new MenuInfo();
                    mi.size=(uint)Marshal.SizeOf(typeof(MenuInfo)); mi.mask=0x40;
                    mi.text=translated; mi.chars=(uint)translated.Length;
                    if(SetMenuItemInfoW(menu,i,true,ref mi)) { changed++; }

                }
            }
            changed+=Localize(GetSubMenu(menu,(int)i),level+1);
        }
        return changed;
    }
    private delegate bool ThreadWindow(IntPtr hwnd, IntPtr param);
    [DllImport("user32.dll")] static extern bool EnumThreadWindows(uint thread, ThreadWindow callback, IntPtr param);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassNameW(IntPtr window, StringBuilder className,int size);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr window);
    static string ClassOf(IntPtr h){
        var c=new StringBuilder(128);
        GetClassNameW(h,c,c.Capacity);
        return c.ToString();
    }
    static string TitleOf(IntPtr h) {
        var b=new StringBuilder(512);
        GetWindowTextW(h,b,b.Capacity);
        return b.ToString();
    }
    public static void Track(Process p) {
        uint owner=(uint)p.Id;
        string lastHint=null;
        IntPtr gameWindow=IntPtr.Zero;
        ThreadWindow polish=delegate(IntPtr h,IntPtr state) {
            uint pid;
            if(GetWindowThreadProcessId(h,out pid)==0 || pid!=owner)return true;
            string cls=ClassOf(h);
            if(cls!="TTVPWindowForm" && cls!="TApplication" && cls!="TTVPHintWindow")return true;
            if(cls=="TTVPWindowForm" && IsWindowVisible(h) && (gameWindow==IntPtr.Zero || GetMenu(h)!=IntPtr.Zero))gameWindow=h;
            string title=TitleOf(h);
            var menu=GetMenu(h);

            if(cls=="TTVPHintWindow") {
                if(title.Length!=0 && title!=lastHint){
                    string next=Hint(title);
                    if(title!=next)SetWindowTextW(h,next);
                    lastHint=next;
                }
                return true;
            }
            if(title!=Caption && (title.Contains("FanDisc-") || cls=="TApplication" ||
                     (cls=="TTVPWindowForm" && menu!=IntPtr.Zero && GetMenuItemCount(menu)>=4))) {
                SetWindowTextW(h,Caption);

            }
            if(menu!=IntPtr.Zero) { int changed=Localize(menu,0);if(changed>0){ DrawMenuBar(h); } }
            return true;
        };
        // 新版在游戏内部绘制存档文字和流程图。只更新本次启动进程的原生窗口。
        uint uiThread=0;
        while (!p.WaitForExit(185)) {
            if(gameWindow!=IntPtr.Zero) {
                uint currentPid;
                uiThread=GetWindowThreadProcessId(gameWindow,out currentPid);
                if(currentPid!=owner||uiThread==0) {gameWindow=IntPtr.Zero;uiThread=0;}
            } else uiThread=0;
            if(uiThread!=0)EnumThreadWindows(uiThread,polish,IntPtr.Zero);
            else {
                try {
                    p.Refresh();
                    foreach(ProcessThread t in p.Threads){
                        using(t)EnumThreadWindows((uint)t.Id,polish,IntPtr.Zero);
                    }
                } catch(InvalidOperationException){} catch(System.ComponentModel.Win32Exception){}
            }
        }
    }
}

internal static class Settings {
    // 配置修改仅限本版 KAG 的全局设置，不写入剧情进度、存档槽或回想文件。
    public const string Face = "Noto Sans SC";
    private static readonly Encoding WireText = new UnicodeEncoding(false,false,true);
    private static readonly Dictionary<string,string> Voices=new Dictionary<string,string>(StringComparer.Ordinal) {
        {"怱壒","心音"},
        {"彫栭棡","小夜璃"},
        {"偄傠偼","いろは"},
        {"偦偺懠彈","その他女"},
        {"堦恀","一真"},
        {"浠搒","莉都"},
        {"杻棦崄","麻里香"},
        {"弔撧","春奈"},
        {"庨壒","朱音"},
        {"恀嵷旤","真菜美"},
        {"僋僔儈","クシミ"},
        {"榓憈","和奏"},
        {"敀愥","白雪"},
        {"怺栱","深弥"},
        {"偝偔傗","さくや"},
        {"儐僉","ユキ"},
        {"梲懢","陽太"},
        {"宑堦","慶一"},
        {"彫懢榊","小太郎"},
        {"庨旤","朱美"},
        {"嬧巕","銀子"},
        {"嵐抭巕","沙智子"},
        {"恀墰","真央"},
        {"楅","鈴"},
        {"惎壺","星華"},
        {"僋儔僂僗","クラウス"},
        {"隳巕","翔子"},
        {"旤棦","美里"},
        {"桪巕","優子"},
        {"昋巕","媛子"},
        {"嶩寧","皐月"},
        {"偦偺懠抝","その他男"},
        {"傾儖","アル"},
    };
    private const int Limit = 4194304;
    private static uint Adler(byte[] raw) {
        uint a=1,b=0;
        foreach(byte v in raw) {a=(a+v)%65521; b=(b+a)%65521;}
        return (b<<16)|a;
    }
    internal static string Read(byte[] bytes) {
        if(bytes.Length<28 || bytes[0]!=254 || bytes[1]!=254 || bytes[2]!=2 || bytes[3]!=255 || bytes[4]!=254 ||
            BitConverter.ToInt64(bytes,5)!=bytes.Length-21 || bytes[21]!=120 || (bytes[21]*256+bytes[22])%31!=0 || (bytes[22]&32)!=0)
            throw new InvalidDataException("设置文件的格式与本版不一致，已保留原文件。");
        long size=BitConverter.ToInt64(bytes,13);
        if(size<=0 || size>Limit || (size%2)!=0)throw new InvalidDataException("设置文件长度有误。");
        byte[] raw=new byte[(int)size];
        using(var src=new MemoryStream(bytes,23,bytes.Length-27,false))
        using(var z=new DeflateStream(src,CompressionMode.Decompress)){
            int offset=0;
            while(offset<raw.Length){
                int n=z.Read(raw,offset,raw.Length-offset);
                if(n<=0)throw new InvalidDataException("设置文件不完整。");
                offset+=n;
            }
            if(z.ReadByte()!=-1)throw new InvalidDataException("设置文件长度不匹配。");
        }
        uint saved=0;
        for(int i=bytes.Length-4;i<bytes.Length;i++)saved=(saved<<8)|bytes[i];
        if(saved!=Adler(raw))throw new InvalidDataException("设置文件校验失败，已保留原文件。");
        return WireText.GetString(raw);
    }
    internal static byte[] Write(string settings) {
        var raw=WireText.GetBytes(settings);
        uint sum=Adler(raw);
        using(var stream=new MemoryStream()){
            stream.Write(new byte[]{254,254,2,255,254},0,5);
            stream.Write(new byte[8],0,8);
            stream.Write(BitConverter.GetBytes((long)raw.Length),0,8);
            stream.WriteByte(120);stream.WriteByte(156);
            using(var z=new DeflateStream(stream,CompressionMode.Compress,true))z.Write(raw,0,raw.Length);
            for(int shift=24;shift>=0;shift-=8)stream.WriteByte((byte)(sum>>shift));
            stream.Position=5;
            stream.Write(BitConverter.GetBytes(stream.Length-21),0,8);
            return stream.ToArray();
        }
    }
    private static string SetValue(string s,string key,string value,string valid) {
        string keyText="\""+key+"\"";
        var pat=new Regex("(?m)^(?<left>[ \\t]*"+keyText+"[ \\t]*=>[ \\t]*)"+valid+"(?=[ \\t]*,?[ \\t]*\\r?$)");
        if(pat.IsMatch(s))return pat.Replace(s,m=>m.Groups["left"].Value+value);
        if(s.Contains(keyText))throw new InvalidDataException("设置字段格式不符，已保留原文件。");
        int pos=s.IndexOf("%[",StringComparison.Ordinal)+2;
        var sep=s.Substring(pos).TrimStart().StartsWith("]")?"":",";
        return s.Insert(pos,"\r\n "+keyText+" => "+value+sep);
    }
    internal static string Fix(string s) {
        if(!Regex.IsMatch(s,@"\A\s*\(const\)\s*%\[") || !s.TrimEnd().EndsWith("]"))
            throw new InvalidDataException("无法辨认系统设置，已保留原文件。");
        s=SetValue(s,"chDefaultFace","\""+Face+"\"","\"[^\"\\r\\n]*\"");
        s=SetValue(s,"chBitmapFont","\"\"","\"[^\"\\r\\n]*\"");
        s=SetValue(s,"chDefaultAntialiased","1","[01]");
        // 只替换已核实的语音表键，不改玩家写下的文字、音量值或其他日文标签。
        return Regex.Replace(s,"(?ms)^[ \\t]*\"voice(?:on)?\"\\s*=>\\s*\\(const\\)\\s*%\\[.*?^[ \\t]*\\]", m=>{
            var block=m.Value;
            foreach(var kv in Voices){
                var from="\""+kv.Key+"\"";
                var to="\""+kv.Value+"\"";
                if(block.Contains(from) && !block.Contains(to))
                    block=Regex.Replace(block,Regex.Escape(from)+@"(?=[ \t]*=>)",to);
            }
            return block;
        });
    }
    internal static bool Apply(string root) {
        string dir=Path.Combine(root,"savedata"), path=Path.Combine(dir,"datasc.ksd");
        Directory.CreateDirectory(dir);
        bool exists=File.Exists(path);
        if(exists && (new FileInfo(path).Length>Limit || (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0))
            throw new IOException("设置文件不是预期的普通文件。");
        byte[] original=exists?File.ReadAllBytes(path):null;
        string old=exists?Read(original):"(const) %[\r\n]\r\n";
        string next=Fix(old);
        if(next==old)return false;
        byte[] bytes=Write(next);
        if(Read(bytes)!=next)throw new InvalidDataException("新配置未能通过复读检查。");
        string temp=Path.Combine(dir,"cn-"+Guid.NewGuid().ToString("N")+".tmp");
        string backup=path+".before-cn.bak";
        try {
            using(var file=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {
                file.Write(bytes,0,bytes.Length);file.Flush(true);
            }
            if(Read(File.ReadAllBytes(temp))!=next)throw new IOException("写入验证失败。");
            if(exists){
                if(!Same(original,File.ReadAllBytes(path)))throw new IOException("游戏配置刚刚发生变化，请关闭游戏后重试。");
                if(!File.Exists(backup))File.Copy(path,backup,false);
                File.Replace(temp,path,null);
            } else File.Move(temp,path);
        } finally {
            if(File.Exists(temp))File.Delete(temp);
        }
        return true;
    }
    private static bool Same(byte[] a,byte[] b) {
        if(a.Length!=b.Length)return false;
        for(int i=0;i<a.Length;i++)if(a[i]!=b[i])return false;
        return true;
    }
}

internal static class Program {
    private const string LanguageFile=@"<?xml version=""1.0"" encoding=""UTF-8"" standalone=""yes""?>
<assembly xmlns=""urn:schemas-microsoft-com:asm.v1"" manifestVersion=""1.0"" xmlns:asmv3=""urn:schemas-microsoft-com:asm.v3"">
  <assemblyIdentity type=""win32"" processorArchitecture=""*"" name=""AppliqueFD.LocalText"" version=""1.0.0.0"" />
  <asmv3:application>
    <asmv3:windowsSettings xmlns=""http://schemas.microsoft.com/SMI/2019/WindowsSettings"">
      <activeCodePage>ja-JP</activeCodePage>
    </asmv3:windowsSettings>
  </asmv3:application>
</assembly>";
    private static readonly UTF8Encoding PlainUtf8=new UTF8Encoding(false);
    private static bool InstallLanguage(string path) {
        if(File.Exists(path)){
            if(new FileInfo(path).Length>16384 ||
               !String.Equals(File.ReadAllText(path,PlainUtf8).Trim().Replace("\r",""),LanguageFile.Trim().Replace("\r",""),StringComparison.Ordinal))
                throw new IOException("这里已有其他版本的启动清单。已保留，未覆盖。\r\n"+path);
            return false;
        }
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
            var bytes=PlainUtf8.GetBytes(LanguageFile);
            f.Write(bytes,0,bytes.Length);
            f.Flush(true);
        }
        return true;
    }
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    private static extern Microsoft.Win32.SafeHandles.SafeFileHandle CreateFileW(string file,uint access,uint share,IntPtr attrs,uint kind,uint flags,IntPtr template);
    [DllImport("kernel32.dll",SetLastError=true)]
    private static extern bool SetFileTime(Microsoft.Win32.SafeHandles.SafeFileHandle file,IntPtr created,IntPtr accessed,ref long written);
    private static void SetStamp(Microsoft.Win32.SafeHandles.SafeFileHandle file,long ticks) {
        if(!SetFileTime(file,IntPtr.Zero,IntPtr.Zero,ref ticks))throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
    }
    internal static Process RunWithLanguage(string game, string args) {
        var info=new ProcessStartInfo(game,args){
            WorkingDirectory=Path.GetDirectoryName(game),UseShellExecute=false
        };
        // Windows 可能缓存同一路径的旧清单。首次安装只在新进程创建时刷新文件时间，随即还原。
        string sidecar=game+".manifest";
        if(File.Exists(sidecar)){InstallLanguage(sidecar);return Process.Start(info);}
        const uint FileWriteAttributes=0x100,ShareAccess=7,OpenExisting=3;
        using(var handle=CreateFileW(game,FileWriteAttributes,ShareAccess,IntPtr.Zero,OpenExisting,0,IntPtr.Zero)){
            if(handle.IsInvalid)throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
            long t=File.GetLastWriteTimeUtc(game).ToFileTimeUtc();
            if(!InstallLanguage(sidecar))return Process.Start(info);
            SetStamp(handle,t+2*TimeSpan.TicksPerSecond);
            try {return Process.Start(info);}
            finally {SetStamp(handle,t);}
        }
    }
    static bool AlreadyOpen(string game) {
        foreach(Process p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(game))) {
            using(p) {
                try {
                    if(String.Equals(p.MainModule.FileName,game,StringComparison.OrdinalIgnoreCase))return true;
                } catch (InvalidOperationException) {} catch (System.ComponentModel.Win32Exception) {}
            }
        }
        return false;
    }
    private static void Run(string root) {
        string game=Path.Combine(root,"appliquefd.exe");
        if(!File.Exists(game)||!File.Exists(Path.Combine(root,"data.xp3"))||!File.Exists(Path.Combine(root,"patch.xp3")))
            throw new FileNotFoundException("请把 appliquefd_cn.exe 放到本作汉化版的游戏目录，和 appliquefd.exe 放在一起。");
        if(AlreadyOpen(game))throw new InvalidOperationException("游戏已经打开。请退出后再使用中文启动器。");
        string[] args=Environment.GetCommandLineArgs();
        bool restore=args.Length==2 && (args[1].Equals("/restore",StringComparison.OrdinalIgnoreCase) ||
                                       args[1].Equals("--restore",StringComparison.OrdinalIgnoreCase));
        InstallCN.Prepare(root,restore);
        if(restore) {
            if(!Environment.UserInteractive)return;
            MessageBox.Show("已切回原资源包，保留现有存档和显示设置。之后可运行原程序。","黄昏的前方 ～面向明天～",MessageBoxButtons.OK,MessageBoxIcon.Information);
            return;
        }
        Settings.Apply(root);
        string flags="";
        flags="-twilightcn=yes";
        using(Process gameProcess=RunWithLanguage(game,flags)){
            if(gameProcess==null)throw new IOException("无法启动 appliquefd.exe。");
            LocalText.Track(gameProcess);
        }
    }
    [STAThread] public static void Main() {
        try {
            string root=AppDomain.CurrentDomain.BaseDirectory;
            string tag;
            using(var hash=SHA256.Create())tag=BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(root.ToUpperInvariant())),0,10);
            bool created;
            using(var gate=new Mutex(true,@"Local\AppliqueFD-CN-"+tag,out created)){
                if(!created)return;
                try { Run(root); } finally {gate.ReleaseMutex();}
            }
        } catch(Exception ex) {
            MessageBox.Show(ex.Message,"黄昏的前方 ～面向明天～",MessageBoxButtons.OK,MessageBoxIcon.Information);
        }
    }
}
}

