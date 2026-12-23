# 修改译稿与重打包

所有命令都在 `majikoi-s` 目录下运行。只改译文需要 Python 3.10 或更高版本和一份未修改的 [v1.0 完整 ZIP](https://github.com/Qwake0908/gal-trans/releases/download/majikoi-s-v1.0/majikoi-s-cn-v1.0.zip)。工具使用 Python 标准库，不会写入游戏目录。

## 从一句台词开始

1. 在[分章](../分章/)里搜索中文、日文、发言标签或语音号。每份 YAML 对应一份 `.bin`。例如[开场](../分章/a1/a1_0500_0.yaml)第 14 条是「众目睽睽之下，少女正活动着筋骨。」
2. 只改该条 `zh` 的内容，保持 UTF-8、双引号和一行一个字段。文本中的英文双引号写成 `\"`，反斜线写成 `\\`。工具按仓库使用的 YAML 子集读取。
3. 将下载的 ZIP 放在当前目录，直接运行以下命令。

```powershell
python -B -X utf8 tools/rebuild.py majikoi-s-cn-v1.0.zip
```

产物是 `build/majikoi-s-cn-rebuilt.zip`，可直接覆盖原版。重打包会复用 v1.0 中的字体、菜单、启动器和运行组件，重写 `Update2.pac` 和 `Config.pac` 中发生变化的部分。每次运行都从同一份 v1.0 ZIP 开始，输出文件会更新。解压到游戏副本，回到对应场景检查字形和换行。

### 字段与控制符

| 字段 | 修改时注意 |
| --- | --- |
| `id`、`script`、`patch_index` | 分别是全稿编号、脚本名、成品字符串下标。保留原值。 |
| `ja`、`jp_index` | 日文对照和原版脚本下标。有异文时另列 `local_ja`。无法按顺序对齐时 `jp_index` 可能为空，回写始终用 `patch_index`。 |
| `speaker_ja`、`type` | 前者便于查发言人。姓名栏本身在 `type: "姓名"` 的条目里。`燕@少女` 只显示「少女」，保留 `@` 和临时称呼。`其他` 类记录不参与改稿。 |
| `zh` | 写正常中文，字码由工具转换。不要把「睽」手动写成「迚」。遇到字表未收录的字会报出编号与缺字，可换用同义表达。 |
| `file`、`row`、`col` | [界面文字](../界面文字.yaml)按表名、行列定位，也只改 `zh`。图片上的文字需要走下方的菜单流程。 |

保留 `@v` 语音号、`@h` 演出、`@s`、`@t`、`@w`、`@m` 等参数，以及 `@k` 续接和原有 `@n` 换行。跨条的「」要结合上下句阅读。结构检查会拒绝改动指令或破坏引号衔接的稿件。不要使用 `python -O` 关闭检查。

[断行脚本](S断行.py)按每行约 27 个全角字、最多三行排版。开引号后的续行留出缩进，优先在标点或短语边界断行。v1.0 在 6,324 条记录中增加了 `@n`，只写入游戏脚本。已有控制符、字号变化或特殊演出需要在游戏里另查。若报告出现「保留引擎折行」编号，请回看相应句子。

[打包器](rebuild.py)会核对输入 ZIP 的 SHA-256 和译稿结构。[PAC 读写](pac.py)按原目录顺序保留未改条目的压缩数据，更新偏移及索引，再解包比较。字表和字体必须同步维护，随附的重打包命令使用固定的 v1.0 字表。详见[字体与编码](../README.md#字体与编码)。

## 可选：重新编译启动器

需要 Windows 的 .NET Framework 4.x 编译器。路径参数指向含 `まじこいＳ.exe` 的原游戏目录，只从程序读取图标。修改[启动逻辑](S启动器.cs)或[窗口文字逻辑](S窗口汉化.cs)后执行以下命令。[文字对照](S窗口文字.json)供查阅，编译时以 C# 常量为准。

```powershell
python -B -X utf8 tools/build_launcher.py "D:\Games\MajikoiS"
python -B -X utf8 tools/rebuild.py majikoi-s-cn-v1.0.zip --launcher
```

## 可选：重做菜单图片

需要原版未修改的 `System.pac`，以及能加载 `playwright` 模块的 Node.js 和 Chrome。脚本默认使用 Windows 标准 Chrome 安装路径，也可通过 `CHROME_PATH` 指定。菜单使用微软雅黑、楷体、华文行楷，字体或浏览器版本不同会影响渲染。

```powershell
python -B -X utf8 tools/menu.py src "D:\Games\MajikoiS"
node tools/S菜单.cjs
python -B -X utf8 tools/menu.py pack "D:\Games\MajikoiS"
python -B -X utf8 tools/rebuild.py majikoi-s-cn-v1.0.zip --menu
```

[菜单工具](menu.py)在 `build/ui/` 提取原图和裁切坐标。修改[菜单文字](S菜单文字.json)、[布局和控件标签](S菜单.cjs)后重新渲染，曲名从界面 YAML 读取，标题使用[中文题字](标题.png)。打包会校验尺寸、文字位置和回读结果。若同时重编了启动器，最后一条命令可同时加 `--menu --launcher`。未指定选项时使用 ZIP 内的对应文件。
