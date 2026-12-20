# CHANGE!

[VNDB](https://vndb.org/v14934) · [中文补丁](https://github.com/Qwake0908/gal-trans/releases/tag/change-v1.1) · [人物与术语](人物与术语.md) · [剧情](剧情/)

本作使用 EAGLS 引擎。这里保存 200 个场景的 24,057 条中文校润稿，其中 18 条能还原日文，附在 `ja` 里。按场景查找文件，编号在全作内唯一。序章从 [sc_pr.yaml](剧情/sc_pr.yaml) 的 22377 开始。

## 改一句台词

例如打开 [sc_a13.yaml](剧情/sc_a13.yaml)，找到编号 2967。改 `zh` 后保存为 UTF-8，保留英文双引号和原有缩进。

- `id` 用于查找文本，不能改动、增删或重复。保留 `ja`。没有姓名栏的条目不加 `speaker`。
- 已有的 `speaker` 可以改译。交换身体时，括号外是身体，括号内是意识。详见[人物与术语](人物与术语.md)。
- 保留 `:NameSuffix`、`(E)`、`(r)`、`(f=2)`、`(f=4)`、`(c=...)`、`(s=...)` 的拼写、参数和顺序。换行沿用原指令。引号和括号尽量用「」和（）。
- 正文最多 255 个 GBK 字节，姓名栏最多 31 个。打包时会检查长度、编码和控制符。网名 `Mi@Okita` 和编号 3469、5155 中的旧标记沿用 v1.1 的显示处理。
- 中文稿按固定的 YAML 格式读取。每个字段独占一行，不要让编辑器改成单引号、多行块或自动折行。

## 重新打包

准备 Python 3.10 或更高版本，只用标准库。从仓库下载完整源码后按以下步骤操作。

1. 下载 [change-cn-v1.1.zip](https://github.com/Qwake0908/gal-trans/releases/download/change-v1.1/change-cn-v1.1.zip)，原样放在本目录，与本文件同级。**不用解压**。后续重打也使用这份底包。
2. 在 `change` 目录运行以下命令。

```powershell
python -B tools/打包.py
```

3. 打开生成的 `发布/change-cn.zip`，把 `CHANGE_CN.exe`、`CH_CN.INI` 和整个 `CNText` 文件夹解压到测试副本中的 `CHANGE.exe` 旁，双击 `CHANGE_CN.exe` 检查改动。

底包也可以放在别处，例如 `python -B tools/打包.py "../change-cn-v1.1.zip"`。遇到校验失败时，请核对下载的文件名，GitHub 自动生成的 Source code 压缩包不能充当补丁底包。

## 文件如何配合

[打包.py](tools/打包.py) 从 v1.1 保留原脚本的匹配信息，用当前译稿重建启动器的 `.cntext` 文本表。脚本会核对底包的 SHA-256，写完后回读 ZIP。无改动时压缩包内的五个文件应与 v1.1 逐字节一致，ZIP 本身的时间戳可不同。

[dialogue_cn.c](tools/dialogue_cn.c) 是底包已编译的对话读取函数源码，供查阅匹配规则。改译时不需要 C 编译器。此工具只重建译文和姓名栏，修改 C 文件不会改变底包中已经编译的函数。
