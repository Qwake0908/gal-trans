using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

static class ChsEntry
{
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string cls, string title);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out int pid);
    [DllImport("user32.dll")] static extern IntPtr GetLastActivePopup(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr GetDlgItem(IntPtr h, int id);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern int GetWindowText(IntPtr h,StringBuilder b,int n);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)]
    static extern IntPtr SendMessageTimeout(IntPtr h,uint msg,IntPtr wp,string text,uint flags,uint ms,out IntPtr result);
    const string title = "悠刻的命运少女";

    static readonly string work = AppDomain.CurrentDomain.BaseDirectory;
    const string exe = "femme_fatale.exe";
    static bool MatchText(string actual,string jp) {
        return actual==jp || actual==Encoding.Default.GetString(Encoding.GetEncoding(932).GetBytes(jp));
    }
    static void SetLabel(IntPtr h,string text) {
        IntPtr result;
        SendMessageTimeout(h,0x000c,IntPtr.Zero,text,2,250,out result);
    }
    static void LocalizeExit(IntPtr main,int pid) {
        IntPtr dialog=GetLastActivePopup(main);
        int owner;
        if(dialog==main || dialog==IntPtr.Zero || GetWindowThreadProcessId(dialog,out owner)==0 || owner!=pid)return;
        var buf=new StringBuilder(128);
        GetWindowText(dialog,buf,buf.Capacity);
        if(!MatchText(buf.ToString(),"終了確認") || GetDlgItem(dialog,1)==IntPtr.Zero || GetDlgItem(dialog,2)==IntPtr.Zero)return;
        IntPtr label=FindWindowEx(dialog,IntPtr.Zero,"Static","終了しますか？");
        if(label==IntPtr.Zero)label=FindWindowEx(dialog,IntPtr.Zero,"Static",Encoding.Default.GetString(Encoding.GetEncoding(932).GetBytes("終了しますか？")));
        if(label==IntPtr.Zero)return;
        SetLabel(label,"要退出游戏吗？");
        SetLabel(dialog,"退出确认");
    }
    static void FollowGame(Process child) {
        // Some editions show their window in a secondary process in the same folder.
        var watch=Stopwatch.StartNew();
        while(true){
            IntPtr win=IntPtr.Zero;
            for(int i=0;i<16;i++){
                win=FindWindowEx(IntPtr.Zero,win,null,title);
                if(win==IntPtr.Zero)break;
                int pid;
                if(GetWindowThreadProcessId(win,out pid)==0)continue;
                try{
                    using(Process ui=Process.GetProcessById(pid)){
                        string path=ui.MainModule.FileName;
                        if(!String.Equals(path,Path.Combine(work,exe),StringComparison.OrdinalIgnoreCase)
                        && !String.Equals(path,Path.Combine(work,"femme_fatale.log"),StringComparison.OrdinalIgnoreCase))continue;
                        while(!ui.WaitForExit(90)) LocalizeExit(win,pid);
                        return;
                    }
                }catch(ArgumentException){}catch(InvalidOperationException){}catch(System.ComponentModel.Win32Exception){}
            }
            if(child.HasExited && watch.ElapsedMilliseconds>5000){
                throw new IOException("游戏在显示主窗口前退出。请检查原版能否正常启动，以及配套文件是否齐全。\n退出码 "+child.ExitCode);
            }
            Thread.Sleep(150);
        }
    }
    [STAThread]
    static int Main() {
        try{
            var opt=new ProcessStartInfo(Path.Combine(work,exe));
            if(!File.Exists(opt.FileName))throw new IOException("请把补丁解压到 femme_fatale.exe 所在的游戏目录。");
            opt.WorkingDirectory=work;
            opt.UseShellExecute=false;
            using(var child=Process.Start(opt)) {
                if(child==null)throw new IOException("无法启动游戏。");
                FollowGame(child);
            }
            return 0;
        }catch(Exception err){
            MessageBox.Show(err.Message,title,MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
    }
}
