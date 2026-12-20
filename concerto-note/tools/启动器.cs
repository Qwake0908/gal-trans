using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("协奏曲笔记 简体中文启动器")]
[assembly: AssemblyProduct("协奏曲笔记 简体中文补丁")]
[assembly: AssemblyVersion("1.0.0.0")]

internal static class ConcertoCN
{
    private static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    private const string Caption = "协奏曲笔记";

    private static string PatchPath(int number)
    {
        return Path.Combine(Root, number == 1 ? "patch.xp3" : "patch" + number + ".xp3");
    }

    private static bool Matches(string path, byte[] content)
    {
        var info = new FileInfo(path);
        if (!info.Exists || info.Length != content.Length) return false;
        byte[] bytes = File.ReadAllBytes(path);
        if (bytes.Length != content.Length) return false;
        for (int i = 0; i < content.Length; i++)
            if (bytes[i] != content[i]) return false;
        return true;
    }

    private static void Install()
    {
        byte[] patch;
        using (Stream data = Assembly.GetExecutingAssembly().GetManifestResourceStream("cn.xp3"))
        {
            if (data == null || data.Length != Payload.Length)
                throw new InvalidDataException("补丁数据不完整，请重新解压。");
            using (var input = new BinaryReader(data))
                patch = input.ReadBytes(Payload.Length);
        }
        using (var sha = System.Security.Cryptography.SHA256.Create())
        {
            if (BitConverter.ToString(sha.ComputeHash(patch)).Replace("-", "") != Payload.Hash)
                throw new InvalidDataException("补丁数据校验失败，请重新解压。");
        }

        // 本作先单独检查 patch.xp3，再从 2 开始连续加载。优先级最高的包相同就直接启动。
        int last = File.Exists(PatchPath(1)) ? 1 : 0;
        for (int n = 2; File.Exists(PatchPath(n)); n++) last = n;
        if (last > 0 && Matches(PatchPath(last), patch)) return;

        int next = last + 1;
        if (next > 1 && File.Exists(PatchPath(next + 1)))
            throw new IOException("游戏目录中的补丁编号不连续。为避免误启用其他补丁，请将本启动器放入干净的日文版目录。");

        // 先写到同目录新文件，完整关闭后改名。File.Move 不覆盖目标文件。
        string dest = PatchPath(next);
        string temp = Path.Combine(Root, "concerto_cn_" + Guid.NewGuid().ToString("N") + ".tmp");
        bool created = false;
        try
        {
            using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                created = true;
                stream.Write(patch, 0, patch.Length);
                stream.Flush(true);
            }
            try { File.Move(temp, dest); created = false; }
            catch (IOException) { if (!Matches(dest, patch)) throw; }
        }
        finally
        {
            if (created) File.Delete(temp);
        }
    }

    [STAThread]
    private static int Main()
    {
        try
        {
            string game = Path.Combine(Root, "concerto.exe");
            if (!File.Exists(game) || !File.Exists(Path.Combine(Root, "data.xp3")) ||
                String.Equals(Assembly.GetExecutingAssembly().Location, game, StringComparison.OrdinalIgnoreCase))
                throw new FileNotFoundException("请将 concerto_cn.exe 放在包含 concerto.exe 和 data.xp3 的游戏目录中，再启动游戏。");

            Install();
            var start = new ProcessStartInfo(game);
            start.WorkingDirectory = Root;
            start.UseShellExecute = false;
            using (Process running = Process.Start(start))
            {
                if (running == null) throw new IOException("游戏启动失败，请检查原版游戏文件。");
            }
            return 0;
        }
        catch (UnauthorizedAccessException)
        {
            MessageBox.Show("无法写入游戏目录。请将游戏放在你有写入权限的文件夹中，再运行启动器。", Caption,
                MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, Caption, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
        return 1;
    }
}
