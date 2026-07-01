# 视频消音大王

一个基于 Python 和 ffmpeg 的视频消音工具，支持基于字幕文件的精确消音。

## 功能特点

- **整段消音**：将包含目标词语的整个字幕片段消音
- **精确消音**：只消音词语本身的时间范围（按字符位置比例计算，更加精确）
- 支持同一字幕片段中多个相同词语的消音
- 基于 SRT 字幕文件进行消音定位

## 目录结构

```
VideoScreenNoiseReduction/
├── video_reconstructed.py    # 主源码
├── dist/
│   ├── 视频消音大王.exe      # 打包后的可执行文件
│   └── ffmpeg.exe            # ffmpeg 工具（必需）
└── README.md
```

## 使用方法

### 直接运行 exe

1. 确保 `ffmpeg.exe` 与 `视频消音大王.exe` 在同一目录
2. 双击运行 `视频消音大王.exe`

### 使用流程

1. 选择视频文件
2. 选择消音模式（整段消音/精确消音）
3. 选择本地 SRT 字幕文件
4. 输入要消音的词语（每行一个）
5. 点击「查看字幕内容」确认字幕加载成功（可选）
6. 点击「开始处理」
7. 选择保存目录

## 从源码运行

### 环境要求

- Python 3.8+
- ffmpeg（需放在脚本同目录或系统 PATH 中）

### 安装依赖

```bash
pip install tqdm
```

### 运行

```bash
python video_reconstructed.py
```

### 打包为 exe

```bash
pip install pyinstaller
pyinstaller --onefile --name "视频消音大王" video_reconstructed.py
```

打包后将 `ffmpeg.exe` 复制到 `dist/` 目录。

## 技术说明

- 使用 ffmpeg 提取视频音频并处理
- 消音使用 ffmpeg 的 `volume` 滤镜，通过 `enable='between(t,start,end)'` 实现时间段消音
- 精确消音算法：根据词语在字幕文本中的位置比例，计算对应的时间范围
- 输出视频使用 AAC 音频编码，确保 MP4 兼容性

## 注意事项

- 字幕文件必须是 SRT 格式
- ffmpeg.exe 必须与程序在同一目录
- 处理过程中会生成临时文件，程序结束后自动清理

## 许可证

本项目仅供学习参考。