using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

// 仅在本次启动的游戏进程中，给原版标题和退出询问换上中文。
// 使用进程外的窗口显示通知，不接收键鼠，不干预游戏选择。
internal sealed class ChineseCaptions
{
    const string Original = "真剣で私に恋しなさい！Ｓ";
    const string Title = "认真和我谈恋爱！S";
    // 顶层标题用 Unicode 标题接口，避免经由游戏的 ANSI 消息处理重新编码。
    [DllImport("user32.dll",CharSet=CharSet.Unicode,ExactSpelling=true)]
    static extern bool SetWindowTextW(IntPtr window,string caption);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,ExactSpelling=true)]
    static extern int GetWindowTextW(IntPtr window,StringBuilder caption,int capacity);
    readonly Process game;
    readonly uint pid;
    delegate void WindowEvent(IntPtr hook, uint kind, IntPtr h, int objectId, int child, uint thread, uint time);
    [DllImport("user32.dll")] static extern IntPtr SetWinEventHook(uint first,uint last,IntPtr module,WindowEvent callback,uint pid,uint thread,uint flags);
    [DllImport("user32.dll")] static extern bool UnhookWinEvent(IntPtr hook);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint id);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h,uint level);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindowEx(IntPtr parent,IntPtr previous,string cls,string caption);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,StringBuilder cls,int size);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageTimeoutW",ExactSpelling=true)]
    static extern IntPtr GetLabel(IntPtr h,uint msg,IntPtr size,StringBuilder text,uint flags,uint timeout,out IntPtr count);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageTimeoutW",ExactSpelling=true)]
    static extern IntPtr SetLabel(IntPtr h,uint msg,IntPtr zero,string text,uint flags,uint timeout,out IntPtr result);

    internal ChineseCaptions(Process gameProcess)
    {
        game=gameProcess;
        pid=(uint)game.Id;
    }
    bool Owned(IntPtr h)
    {
        uint owner;
        return h!=IntPtr.Zero && GetWindowThreadProcessId(h,out owner)!=0 && owner==pid;
    }
    static string Read(IntPtr h)
    {
        var buf=new StringBuilder(128);
        IntPtr count;
        return GetLabel(h,0x000D,(IntPtr)buf.Capacity,buf,2,200,out count)==IntPtr.Zero ? "" : buf.ToString();
    }
    void Write(IntPtr h,string text)
    {
        IntPtr result;
        if (Owned(h)) SetLabel(h,0x000C,IntPtr.Zero,text,2,200,out result);
    }
    void Localize(IntPtr h)
    {
        if(!Owned(h) || GetAncestor(h,2)!=h) return;
        var buffer=new StringBuilder(128);
        if(GetWindowTextW(h,buffer,buffer.Capacity)==0) return;
        string caption=buffer.ToString();
        if(caption!=Original && caption!=Title) return;
        var cls=new StringBuilder(80);
        GetClassName(h,cls,cls.Capacity);
        bool popup=cls.ToString()=="#32770";
        if(popup)
        {
            IntPtr line=IntPtr.Zero;
            for(int i=0;i<12;i++)
            {
                line=FindWindowEx(h,line,"Static",null);
                if(!Owned(line)) break;
                var question=Read(line).Trim();
                if(question=="ゲームを終了しますか？" || question=="ゲームを終了しますか?")
                    Write(line,"要退出游戏吗？");
            }
        }
        if(caption==Original && Owned(h))
        {
            if(popup) Write(h,Title);
            else SetWindowTextW(h,Title);
        }
    }
    void Changed(IntPtr hook,uint kind,IntPtr h,int objectId,int child,uint thread,uint time)
    {
        if(objectId==0 && child==0 && !game.HasExited) Localize(h);
    }
    internal void Run()
    {
        if(pid==0 || game.HasExited) return;
        WindowEvent callback=Changed;
        IntPtr show=SetWinEventHook(0x8002,0x8002,IntPtr.Zero,callback,pid,0,0);
        IntPtr dialog=SetWinEventHook(0x0010,0x0010,IntPtr.Zero,callback,pid,0,0);
        IntPtr names=SetWinEventHook(0x800C,0x800C,IntPtr.Zero,callback,pid,0,0);
        try
        {
            if(!game.HasExited) Localize(game.MainWindowHandle);
            if(show==IntPtr.Zero && dialog==IntPtr.Zero && names==IntPtr.Zero) return;
            using(var loop=new ApplicationContext())
            using(var timer=new Timer())
            {
                timer.Interval=500;
                timer.Tick+=delegate { if(game.HasExited) loop.ExitThread(); };
                timer.Start();
                Application.Run(loop);
            }
        }
        finally
        {
            foreach(var hook in new[]{show,dialog,names}) if(hook!=IntPtr.Zero) UnhookWinEvent(hook);
            GC.KeepAlive(callback);
        }
    }
}
