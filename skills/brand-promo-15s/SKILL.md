---
name: brand-promo-15s
description: 15 秒品牌宣传片模版（弦度出品，四个模版：promo 宣传片 / flipbook 翻页书 / carousel 轮播环螺旋 / fan 魔术扇卡墙）。只换素材、文案、品牌、BGM，就能出一条新片子：自动切 9:16 卡片、查硬切和字幕、测 BGM 节拍并找 drop、对拍生成 hyperframes 工程、预览、正式导出。用户提到「用模版做一条宣传片」「换素材/文案出一版」「翻页书/轮播环/魔术扇/宣传片模版」时使用。
---

# brand-promo-15s

一条 15 秒、1920×1080/30fps 的卡片式品牌片。fan / carousel / flipbook 结构固定为：开场（0–5s）→ 5.0s drop → 卡片段 → 主角卡全屏 → 琴弦 + 品牌 Logo（片尾至少 3.6s）。promo 是五段式（琴弦品牌 → 滚字卡 → 构图卡 → 数字 → Logo），没有 drop，片尾 2.5s。
所有动画都按 BGM 的节拍自动对齐（模版里写的是「目标秒数」，生成时吸附到最近的拍子）。

| template | 来源 | 开场 | drop 之后 | 状态 |
|---|---|---|---|---|
| `fan` | V3 | 魔术扇，每拍升起一张 | 分组卡墙 + 数字 → 主角卡全屏 | ✅ |
| `carousel` | V2 | 3D 轮播环，每拍转一格 | 螺旋炸开 + 数字 → 主角卡飞出全屏 | ✅ |
| `flipbook` | V1 | 翻页书 | 卡片网格炸开 + 计数 → 归类成组 → 主角卡 | ✅ |
| `promo` | 原宣传片 | 琴弦拨动 + 品牌名 | 老虎机滚字 / 构图卡 / 数字拆分（无 drop、无音效） | ✅ |

## 环境自检（每次开工第一步，不用问用户）

先跑 `python3 <skill目录>/scripts/envcheck.py`。它检查 ffmpeg / ffprobe / node / npx。
缺工具就运行 `python3 <skill目录>/scripts/envcheck.py --install --write-path`：会自动下载到 `~/.local`（macOS arm64，不需要 Homebrew、不需要 sudo），并把路径写进 `~/.zshrc`。装完让用户重开终端，直接继续也行——`build.py` 启动时会自己补 PATH。
缺 `python3` 或 `swiftc` 属于系统问题，让用户运行 `xcode-select --install`（`swiftc` 只用于字幕检测，缺了自动跳过）。渲染需要 Google Chrome，缺了提醒用户装一个。

## 流程（每步做完停下汇报，等用户确认）

0. **环境自检**：按上一节跑一遍，缺什么补什么。
1. **每次调用先问两样**：本条的文案（kick / 理念句 / 数字 / 主标题 / 标语 / 页脚），以及本条的素材文件夹（素材可能是任何行业，比如健身，不一定是乐器）。不沿用上一条的文案，也不从示例里拿。BGM 不急，可以之后再问。
2. **自动挑片（可选，代替第 3 步手选）**：`new <素材文件夹> <模版> --out my.json [--music bgm] [--last N]`。
   扫素材、切镜头，按清晰度（拉普拉斯方差 < 12 记为模糊）和 OCR 字幕检测打分，按模版需要的段数自动分配每文件的段数（2–6 段），生成 `my.json` 草稿、`my_pick.md`（片段清单）和 `my_pick.jpg`（候选图）。
   `--last N` 只取按文件名排序的最后 N 个，适合先试样片。草稿里的文案和品牌还是示例的，要改。
   注意：`new` 挑的是“看起来干净”的段，浅景深特写也可能被当成模糊排掉，看 `_pick.md` 再定。

3. **选模版、写配置**（不用 new 时）：从 `examples/`（fan_xiandu_v3 / carousel_xiandu_v2 / flipbook_xiandu_v1 / promo_xiandu，都是弦度的真实配置）复制最接近的一份到用户的工作目录，改 `template`、`clips`、`layout`、`copy`、`brand`、`music`。字段说明见 `reference/config.md`。
   - 素材是「原片 + 入点表」：每张卡写 `src / in / dur`，可选 `zoom / y0 / cx` 调 9:16 裁切位置。
   - 横版原片做主角卡 → 自动生成同源同帧的全景，卡片展开成全屏；竖版原片 → 全高居中 + 同镜头模糊铺底。
4. **BGM**：如果 `music.from` 没填，先跑 `music`，把候选（drop 时间、起伏 dB、BPM、试听文件）给用户挑，填进 `music.from`。
5. **切卡 + 检查**：`prep`。读 `<project>/_work/report.md`，有 ⚠ 的卡（硬切 / 黑场 / 顶部或底部疑似字幕）抽 1~2 帧看，确认后改入点或裁切再跑。检测会误报（琴弦、琴键也会被当成字幕），不要不看就删。
6. **预览**：`preview` → `<output>_preview.mp4`（draft 画质）。给用户看，按反馈改配置重跑。
7. **正式导出**：`final` → `<output>`（delivery 画质，响度统一到 `loudness`，默认 −14 LUFS，峰值约 −1 dB，时长截到 15.00s）。

```bash
B="<skill目录>/scripts/build.py"   # skill 加载时会给出目录；插件安装的在 ~/.claude/plugins/cache/ 下
python3 $B my.json music     # BGM 候选
python3 $B my.json prep      # 切卡 + 检查
python3 $B my.json preview   # 生成 + check + 预览
python3 $B my.json final     # 正式导出
```

输出只有一行「成功 · 时长 · 尺寸 · 响度 · 路径」或报错；日志都在 `<project>/_work/`。不要读大日志，用 grep。

## 注意
- BGM 必须是完整曲目（至少 60 秒）。15 秒的截取做节拍检测会失败，报错会提示。`music.src` 不存在或是 TODO 时，启动会直接报错。
- 调色：`grade.lut` 填 `.cube` 文件路径，会先套 LUT 再做模版自带的调色。改了 LUT 会重切所有卡片。
- BGM 分析按源文件记缓存，换了文件会自动重新分析。
- 字幕检测依赖 macOS 自带的 Vision OCR（首次运行自动编译 `lib/ocr_vision.swift`）。没有 swiftc 或 OCR 失败时，这一步会跳过，`new` 的报告里会写明。
- 需要 `ffmpeg`、`ffprobe`、`npx`（hyperframes@0.8.225 会自动下载）、`python3`（只用标准库）。
- 切过的卡按参数缓存（`*.spec.json`），改了入点/裁切才会重切。
- 文案标记：`[词]` 高亮成品牌色，`**词**` 加粗，`\n` 换行。
- 卡片少于模版需要的数量时，同一个 clip id 可以在不同位置重复用。
- 音效（CC BY）署名见 `assets/sfx/CREDITS.md`，发布时要带上 sfx_003 / 005 / 007 的署名。
- 看画面一次最多 2 张图；要批量判断就写脚本，把结论写成文字。
