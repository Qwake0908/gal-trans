using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("认真和我谈恋爱！S")]
[assembly: AssemblyDescription("简体中文启动器")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class MajikoiLauncher
{
    // 只认启动器所在目录的游戏。其他目录里同名的进程不参与检测和设置。
    static Process FindGame(string game)
    {
        Process found = null;
        foreach (var p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(game)))
        {
            try
            {
                if (found == null && !p.HasExited &&
                    String.Equals(p.MainModule.FileName, game, StringComparison.OrdinalIgnoreCase))
                    found = p;
            }
            catch (InvalidOperationException) { }
            catch (System.ComponentModel.Win32Exception) { }
            if (p != found) p.Dispose();
        }
        return found;
    }

    static void RunGame(ProcessStartInfo info, string game)
    {
        using (var existing = FindGame(game))
            if (existing != null) return;
        using (var self = Process.GetCurrentProcess())
        {
            // 老版本在本机多核启动时偶尔会在显示窗口前退出。只在初始化时使用一个逻辑核。
            IntPtr original = self.ProcessorAffinity;
            long bits = original.ToInt64();
            IntPtr single = new IntPtr(bits & -bits);
            Process started;
            try
            {
                if (single != original) self.ProcessorAffinity = single;
                started = Process.Start(info);
            }
            finally
            {
                if (single != original) self.ProcessorAffinity = original;
            }
            using (var loader = started)
            {
                if (loader == null) throw new IOException("未能启动本地日语运行组件。");
                var watch = Stopwatch.StartNew();
                while (watch.ElapsedMilliseconds < 12000)
                {
                    using (var running = FindGame(game))
                    {
                        if (running != null)
                        {
                            if (running.WaitForExit(3000))
                                throw new IOException("游戏在启动时退出了。请重新打开 MajikoiS_CN.exe。若反复出现，请核对原游戏的运行文件。");
                            if (single != original && running.ProcessorAffinity == single)
                                running.ProcessorAffinity = original;
                            new ChineseCaptions(running).Run();
                            return;
                        }
                    }
                    if (loader.HasExited && loader.ExitCode != 0)
                        throw new IOException("启动失败，错误码 " + loader.ExitCode + "。请核对原游戏及补丁文件是否齐全。");
                    Thread.Sleep(120);
                }
                throw new IOException("未检测到本目录的游戏进程。若游戏没有打开，请检查原游戏和 MajikoiS_LE 文件夹。");
            }
        }
    }

    [STAThread]
    static int Main()
    {
        const string name = "まじこいＳ.exe";
        const string title = "认真和我谈恋爱！S";
        const string profile = "abea32a6-021d-424e-8176-07ca3b3736b1";
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string game = Path.Combine(dir, name);
        string runtime = Path.Combine(dir, "MajikoiS_LE");
        try
        {
            foreach (string file in new string[]{
                name, "Script.pac", "Update2.pac", "font.otf", "Config.pac", "System.pac", "uif_config.json", "version.dll",
                @"MajikoiS_LE\LEProc.exe", @"MajikoiS_LE\LECommonLibrary.dll",
                @"MajikoiS_LE\LoaderDll.dll", @"MajikoiS_LE\LocaleEmulator.dll", @"MajikoiS_LE\LEConfig.xml"
            })
                if (!File.Exists(Path.Combine(dir, file)))
                    throw new FileNotFoundException("找不到 " + file + "。\r\n请把完整补丁解压到日文版 まじこいＳ.exe 所在目录，保留 MajikoiS_LE 子目录。");
            var info = new ProcessStartInfo(Path.Combine(runtime, "LEProc.exe"),
                "-runas " + profile + " \"" + game + "\"");
            info.UseShellExecute = false;
            info.WorkingDirectory = dir;
            using (var gate = new Mutex(false, @"Local\MajikoiS_CN_Startup"))
            {
                try { if (!gate.WaitOne(0)) return 0; }
                catch (AbandonedMutexException) { }
                try { RunGame(info, game); }
                finally { gate.ReleaseMutex(); }
            }
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, title, MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
    }
}
