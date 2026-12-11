# shopee-automation-kit

跨境电商运营的自动化工具箱。两件事：

1. **视频 → 学习手册**：把一条技术讲解视频（B 站等）拆成「逐句转写 + 逐帧 OCR」，再据此生成带关键画面的精讲 docx。
2. **运营执行模板**：虾皮 0-1 的上架、数据、验货三步骨架（见 `docs/`）。

定位很明确：**给不会写代码的运营用**。你要做的只是把视频链接丢进去，剩下全在本地跑。

---

## 一、流水线长什么样

```
video.mp4
   │
   ├─[1] asr.py ──────────→ transcript.json / transcript.txt   （逐句口播，带时间戳）
   │
   ├─[2] frames_ocr.py ───→ frames/f_XXXX.jpg + frames_ocr.txt （1 秒 1 帧，去重后逐帧识字）
   │
   └─[3] docx_kit.py ─────→ 精讲手册 .docx（章节 + 关键画面 + 逐句附录）
```

三个阶段都可以单独跑，也可以只跑其中一个。

### 实测（Windows 本机，CPU 转写）

| 视频时长 | 抽帧 | 去重后 | 转写耗时 | 总耗时 |
|---|---|---|---|---|
| 254 秒 | 254 | 144 | 约 470 秒 | 约 15 分钟 |
| 226 秒 | 226 | 159 | 约 454 秒 | 约 13 分钟 |
| 203 秒 | 203 | 129 | 约 431 秒 | 约 12 分钟 |

结论：**CPU 也能跑，但一条 3~4 分钟的视频要 12~15 分钟**。适合睡前挂着跑。

---

## 二、怎么用

### 0. 装依赖

```bash
pip install -r requirements.txt
```

还需要 `ffmpeg` 在 PATH 里（Windows 可下静态包，把 `bin` 目录加进环境变量）。

### 1. 准备目录

```
BV1xxxxxxxxx_主题/
└── video.mp4
```

### 2. 抽音 + 转写

```bash
python pipeline/asr.py BV1xxxxxxxxx_主题
export FFMPEG=/path/to/ffmpeg      # 可选，不设就用 PATH 里的 ffmpeg
```

得到 `transcript.json`（start/end/text）和 `transcript.txt`（`[00:12-00:18] 文本`）。

### 3. 抽帧 + OCR

```bash
python pipeline/frames_ocr.py BV1xxxxxxxxx_主题
```

得到 `frames/f_0000.jpg …`（索引 ≈ 该帧对应的秒数）、`frames_ocr.json`、`frames_ocr.txt`。

### 4. 写手册

参照 `pipeline/docx_kit.py`：它封装了封面、章节标题、正文、要点、表格、嵌图、金句卡、时间轴附录。

```python
from docx_kit import Manual
m = Manual(title="标题", subtitle="副标题", frames_dir=".../frames")
m.cover_meta([("UP 主", "xxx"), ("时长", "3 分 23 秒")])
m.h1("01　数在哪")
m.para("正文……")
m.img("f_0014.jpg", "图注 · 画面 00:14")
m.table(["章", "标题"], [["01", "数在哪"]])
m.save("手册.docx")
```

---

## 三、踩过的坑（照抄即可避开）

1. **CUDA 基本别指望**：`WhisperModel(device="cuda")` 常报 `Library cublas64_12.dll is not found`。`asr.py` 已改成先试 CUDA、失败自动回落 `cpu + int8`。
2. **faster-whisper 不要直接传音频路径**：某些 `av` 版本会抛 `TypeError: open() got an unexpected keyword argument 'metadata_errors'`。正确做法是用 `wave` 读出 PCM，转成 `float32` 的 numpy 数组再喂给 `model.transcribe()`。
3. **不一定有 ffprobe**：只用 `ffmpeg -i` 读 stderr 里的 `Duration` / `Video:` 行即可，别把脚本写成依赖 ffprobe。
4. **PowerShell 前台 5 分钟会超时**：长任务必须后台跑 + 轮询，否则命令被掐断。
5. **抽帧去重别用 PIL 直接比对**：先把每帧缩成 9x8 灰度图算 dHash，与上一张保留帧的汉明距离 > 8 才留下，能把 200 多帧压到 130~160 帧，关键画面一帧都不丢。

---

## 四、目录

```
pipeline/
  asr.py          视频 → 音频 → 逐句转写
  frames_ocr.py   1fps 抽帧 → dHash 去重 → RapidOCR 逐帧识字
  docx_kit.py     python-docx 排版封装（封面/章节/表格/嵌图/时间轴）
docs/
  shopee-0-1.md   虾皮 0-1 的六阶段骨架与验收标准
requirements.txt
```

---

## 五、边界

- 仓库**不含**任何视频原片、字幕文件或他人讲解稿的全文；转写与截图只在本地生成，用于个人学习。
- 手册里的「可执行清单」「容易踩的坑」这类小节，属于个人解读，会在正文里显式标注「非原片内容」。
- 平台规则、费率、后台名称等会随时间变化，落地前请以官方后台为准。
