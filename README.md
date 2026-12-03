# xiandu-promo-skills

弦度的 Claude Code 插件仓库。目前包含一个 skill：**`brand-promo-15s`**，用来做 15 秒卡片式品牌宣传片，内含 4 个模版：

| 模版 | 片子 |
|---|---|
| `promo` | 宣传片（琴弦 → 滚字卡 → 构图卡 → 数字 → Logo） |
| `flipbook` | 翻页书 / 网格爆散 |
| `carousel` | 3D 轮播环 / 螺旋 |
| `fan` | 魔术扇 / 卡墙 |

只换素材、文案、品牌、BGM，就能出一条新的 15 秒片子。skill 会自动切 9:16 卡片、检查硬切和字幕、测 BGM 节拍并找 drop、对拍生成 hyperframes 工程、出预览、正式导出（1920×1080 / 30fps）。

## 安装

仓库地址：`github.com/wagbf12345-hash/xiandu-promo-skills`。

在 Claude Code 对话框里：

```bash
/plugin install xiandu-promo --marketplace wagbf12345-hash/xiandu-promo-skills
```

问 `Add marketplace?` 时输入 `y`，然后选 user 作用域，装好即可。

在终端里也可以：

```bash
claude plugin install xiandu-promo --marketplace wagbf12345-hash/xiandu-promo-skills
```

桌面 App 里 `/plugin` 不可用时：点输入框旁边的 `+` → Plugins → Add marketplace，填 `wagbf12345-hash/xiandu-promo-skills`，再 Add plugin。

安装后新开一个会话，说「用模版做一条宣传片」「翻页书 / 轮播环 / 魔术扇模版」就会触发。

## 使用

准备三样东西：**文案**（kick / 理念句 / 数字 / 主标题 / 标语 / 页脚）、**素材文件夹**、**完整 BGM**（至少 60 秒）。

```bash
# 装好后的路径（版本号会随更新变化）
B=~/.claude/plugins/cache/xiandu-promo-skills/xiandu-promo/<版本>/skills/brand-promo-15s/scripts/build.py
python3 $B new <素材文件夹> fan --out my.json --music <BGM文件>
python3 $B my.json music      # 看 drop 候选
python3 $B my.json prep       # 切卡 + 查硬切/黑场/字幕
python3 $B my.json preview    # draft 预览
python3 $B my.json final      # 成片
```

`examples/` 里是弦度自己的真实配置（路径是 `/Volumes/...`），复制后要把 `footage_root`、`music.src`、`clips[].src` 改成自己的。

## 环境要求

skill 每次开工会先做环境自检；缺 ffmpeg / node 时可以自动装：

```bash
python3 <skill目录>/scripts/envcheck.py --install --write-path
```

装到 `~/.local`，不需要 Homebrew / sudo（macOS Apple Silicon）。也可以手动准备：

- **macOS**：标题字体用系统自带的 Songti SC / Hiragino Sans GB；字幕检测用 macOS Vision OCR（缺 `swiftc` 会自动跳过，不影响出片）
- **ffmpeg / ffprobe**
- **python3**（只用标准库）
- **node / npx**：首次渲染会自动下载 `hyperframes@0.8.225`，需要网络
- **Google Chrome**（渲染用）

## 更新

```bash
claude plugin update xiandu-promo
```

更新后重启会话生效。

## 说明

- **BGM 和素材不在仓库里**，请自行准备并处理版权。
- 音效为 CC BY 协议，成片发布时请带上 `skills/brand-promo-15s/assets/sfx/CREDITS.md` 里 `sfx_003` / `sfx_005` / `sfx_007` 的署名。
- 内部使用，见 [LICENSE](LICENSE)。
