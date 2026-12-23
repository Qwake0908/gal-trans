# 悠刻的命运少女（悠刻のファムファタル）

[下载完整补丁](https://github.com/Qwake0908/gal-trans/releases/download/femme-fatale-v1.0/femme-fatale-cn-v1.0.zip) · [发布说明](https://github.com/Qwake0908/gal-trans/releases/tag/femme-fatale-v1.0) · [VNDB](https://vndb.org/v50072)

## 安装与启动

适用于能正常启动的对应 Windows 版。退出游戏，备份游戏目录和存档，将 ZIP 内的文件直接解压到 `femme_fatale.exe` 所在目录，合并文件夹并替换同名文件。无需预装其他汉化。**覆盖后原入口也会显示中文。**

| 入口 | 用途 |
| --- | --- |
| `femme_fatale_chs.exe`（推荐） | 启动原游戏，并把右上角 X 的确认框显示为中文。需要 .NET Framework 4.x。 |
| `femme_fatale.exe` | 直接使用中文资源。在中文系统上点 X 可能出现乱码，可从游戏菜单退出。 |

两个入口共用游戏根目录的资源和原存档目录 `文档\ESCUDE\FemmeFatale\save`。若目录中另有 `femme_fatale_gpt4o.exe`，它会读取另一套译稿。旧独立版的 `CHS` 目录和 `FemmeFatale_CHS` 存档不会自动迁移。

补丁不含游戏本体，不改动原主程序、授权或运行环境。若现有版本自带 `Mai@KF.dll` 和 `femme_fatale.exe.org`，请保留它们。需要恢复原语言时，移除本次新增的文件，再放回安装前备份。

在已有中文资源的游戏副本中实测了两个入口的启动、标题和退出确认。未取得完整的纯日文安装版做实机验证，未逐条跑完剧情。

## 译稿来源与范围

本版以摸摸鱼 ACG 的 Sakura（`sakura-galtransl-14b-v3.8`）稿为底稿，与署名 ShiraYuki Noa 的 GPT-4o 稿交叉校润，参考游戏内保留的日文资料及部分语音。模型名称沿用原补丁标注。字库、界面图及中文显示支持沿用摸摸鱼 ACG 的资源。

没有取得完整的日文剧情文本。187 个场景的 32,377 条剧情消息收录中文定稿。校润重点包括人物称呼、指代、叙述语气、断行和术语一致性，部分段落只核对了姓名、称呼及格式。资料表保留了 657 条日中对照，其中部分按原表顺序配对。另收录 20 条音乐标题、236 条附录消息及 208 条带时间的感言字幕。

[剧情](剧情/) · [资料对照](资料对照.yaml) · [附录](附录/) · [人物与术语](人物与术语.md) · [人物对照](人物对照.csv) · [场景记录](场景记录.csv) · [音乐鉴赏](音乐鉴赏.csv) · [注音对照](注音对照.csv) · [分歧定稿](分歧定稿.csv)

## 修改译稿与打包

1. 使用 Python 3.11 或更新版本，无需第三方库。将上方下载的 `femme-fatale-cn-v1.0.zip` 原样放在 `打包.cmd` 旁边。工具从本地 ZIP 读取字库、界面图、演出脚本和启动器。
2. 保持 UTF-8 和现有字段布局。剧情与资料修改 `zh`，音乐修改 `音乐鉴赏.csv` 的「校润建议」列。姓名栏改 `资料对照.yaml` 的「姓名栏」条目，剧情中的 `speaker` 仅供查阅。附录字幕的 `start_ms` 和 `end_ms` 以毫秒为单位。
3. 保留消息顺序、ID、控制符和私有字形。用 `<r>` 换行，正文每行尽量控制在 28 个全角字符内。工具按现有的单行 JSON 值格式读取 YAML，请勿重排为多行字符串。
4. 双击 `打包.cmd` 或在本目录执行 `python -B -X utf8 tools/build.py`。输出为 `发布/femme-fatale-cn.zip`。工具会核对消息、数据库、字幕和字形，并回读压缩包。换行和分页仍需在游戏里复核。

[打包脚本](tools/build.py)处理 ESC-ARC2 资源包，目录结构参考 GARbro 的 ArcBIN 实现。[可选启动器源码](tools/Launcher.cs)用于将游戏的退出框显示为中文。只改译文时无需编译。若修改启动器，可在本目录用 .NET Framework 的 C# 编译器生成新文件，再替换输出包中同名文件。

```bat
"%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe" /target:winexe /platform:x86 /codepage:65001 /optimize+ /out:femme_fatale_chs.exe /reference:System.Windows.Forms.dll tools\Launcher.cs
```
