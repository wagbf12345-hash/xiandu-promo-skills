# 配置字段（JSON）

```jsonc
{
  "template": "fan",                       // promo | flipbook | carousel | fan
  "project": "./my_project",               // 生成的 hyperframes 工程目录（相对配置文件）
  "output": "./成片.mp4",                  // final 输出；preview 输出为 成片_preview.mp4
  "footage_root": "/Volumes/素材/视频/",   // clips[].src 的相对路径以此为根
  "loudness": -14,                         // final 响度目标 LUFS，null = 不处理
  "sfx_gain": 1.0,                         // 全部音效音量倍数

  "grade": { "lut": "/path/look.cube", "saturation": 0.85 },   // lut 可选：.cube 3D LUT，先套再做模版调色；改了会重切
  "music": { "src": "/path/曲子.flac", "from": 139.855 },   // src 必须是完整曲目（≥60s）；from = 15s 窗口起点；drop 自动对到 +5.0s。不填先跑 music

  "brand": {                               // 片尾 Logo 与主色，全部可选（默认弦度）
    "name": "弦度", "en": "XIANDU",
    "tagline": "让专业被看见，让成果[会说话]。",
    "foot": "教育机构品牌影像 · 内容策划 · 专业拍摄 · 后期剪辑 · 影像调色",
    "accent": "#d9a55b", "ink": "#f2ebe0", "mute": "#b2a694", "ground": "#0c0a08"
  },

  "copy": {
    "intro": { "kick": "OUR PHILOSOPHY · **创作理念**", "line1": "把[声音]", "line2": "翻译成[画面]",
               "body": "第一行\n第二行", "tags": ["指弹", "钢琴"] },        // tags 不填 = 开场卡片 label 去重
    "stats": { "kick": "教育机构品牌内容启动计划", "num": 30, "line1": "条专业视频", "num2": 7, "line2": "天完成拍摄" },
    "hero":  { "line1": "兼顾内容价值", "line2": "与[视觉美感]", "sub": "构图 · 光影 · 节奏 · 色彩 · 叙事" }
  },

  "clips": {                               // 卡片 id → 原片入点。id 只能用字母数字
    "gf1": { "src": "专题系列/吉他.mp4", "in": 8.8, "dur": 3.0,
             "zoom": 0.7,                  // 竖版=卡宽占画面宽的比例；横版=卡高占画面高的比例（默认 1）
             "y0": 0.28,                   // 裁切顶边位置（画面高的比例），默认居中；用来避开烧进去的字幕
             "cx": 0.5,                    // 水平位置 0 左 … 1 右
             "saturation": 0.85,           // 调色饱和度（默认 grade.saturation 或 0.85）
             "label": "指弹" }             // 卡片角标 / 开场词表
  },

  "layout": { ... },                       // 每个模版不同，见下

  "plates": {                              // 可选的模糊底图（横版素材），不填用主角卡的模糊画面
    "wall": { "src": "品牌计划/音乐会.mp4", "in": 4.2, "dur": 4 },
    "end":  { "src": "品牌计划/音乐会.mp4", "in": 4.2, "dur": 4 }
  }
}
```

## layout · fan（魔术扇 / 卡墙）
```jsonc
"layout": {
  "fan": ["gf1", "px2", "..."],            // 5–12 张，最后一张是第 0 帧的牌堆顶
  "groups": [                              // 1–4 组，卡墙最多 36 张
    { "name": "乐器特写", "cols": 4, "clips": ["..."] },
    { "name": "现场全景", "cols": 3, "rows": [3, 2, 2], "clips": ["..."] },   // rows 可选：每行几张
    { "name": "采访", "cols": 1, "clips": ["..."] }
  ],
  "hero": "pt2",                           // 必须在某个 group 里；时长 ≥ 3s 最好（会以 ≤0.45× 慢放跨两段）
  "hero_mode": "auto"                      // auto（横版原片→全景展开）| blur（总是全高居中 + 模糊铺底）
}
```

## layout · carousel（轮播环 / 螺旋）
```jsonc
"layout": {
  "ring":  ["tw2", "wh2", "..."],          // 8–16 张围成 3D 环，开场每拍转一格；卡背印品牌名首字
  "helix": ["tw1", "..."],                 // 12–30 张，drop 时从中心炸成螺旋；按分组顺序排
  "hero":  "wh1"                           // 从螺旋后面飞出来变全屏，可以不在 helix 里
}
```

## layout · flipbook（翻页书 / 网格爆散）
```jsonc
"layout": {
  "pages":  ["pb", "gd1", "..."],          // 6–16 页；最后一页留在牌堆顶，也必须在某个 group 里
  "groups": [                              // 1–4 组，合计 12–30 张；count = 标签上的数字（默认张数）
    { "name": "教育口播", "count": 15, "clips": ["..."] },
    { "name": "教师采访", "count": 6, "clips": ["..."] }
  ],
  "hero": "gd3"                            // 必须在某个 group 里
}
```
flipbook 多一张开场底图：`plates.intro`。同一段素材想换个起点重复用，就在 clips 里另起一个 id（例：gd1b = gd1 的入点 +1.5s）。

## layout · promo（原宣传片）
```jsonc
"layout": {
  "reel":    ["g1", "g2", "g3", "g4"],     // 2–6 张，在磨砂卡里每 2 拍切一张；label 显示在卡上
  "compose": [                             // 3–5 张构图卡，中间那张和上一段的卡做匹配剪辑
    { "clip": "k2", "guide": "leading" },  // guide: leading 引导线 | diagonal 对角线 | triangle 三角 | vertical 竖直 | center 中心点
    { "clip": "k1", "guide": "triangle", "title": "三角", "en": "TRIANGLE" }   // title / en 可选，默认用 guide 的名字
  ],
  "stats":   ["m1", "j1", "m2"]            // 1–4 段全屏素材，clips 里要写 "kind": "full"（可加 zoom / cx / cy 放大裁切）
}
"copy": {
  "intro":      { "hud_l": "XIANDU STUDIO", "hud_r": "**公司简介** / PROFILE", "line": "专注教育行业的[影像创作]与品牌内容服务商" },
  "philosophy": { "kick": "...", "w1": "把", "slot1": ["声音", "旋律", "情绪"], "w2": "翻译成", "slot2": ["画面", "色彩", "光影"], "body": "..." },
  "compose":    { "title": "兼顾 内容价值 与 [视觉美感]", "sub": "构图 · 光影 · 节奏 · 色彩 · 叙事" },   // 空格分词，一个词一个词亮起
  "stats":      { "kick": "...", "num": 30, "line1": "条专业视频", "small": "7 天完成拍摄", "chips": [[18, "教育口播"], [5, "教师采访"]] }
}
```
promo 的分段点吸附在 3.68 / 7.37 / 11.05 / 12.43s 附近的拍子上；BGM 窗口不做 drop 对齐（`music.from` 就是起点）。
构图段的背景用中间那张卡的模糊画面，片尾底图默认用它右边那张的。品牌暗色 `brand.accent_dark`（纸色背景上的高亮，默认 #a5702e）。

## 时间结构（fan，BGM drop 在 5.0s）
开场扇开 ≈1.0s → 每拍升起一张（1.4–3.95s）→ 4.15 收扇 → drop 前一拍移到中心 → 5.0 白闪 + 三组卡在 drop 和后两拍落位 →
≈6.5 数字文案 → ≈8.45 卡墙退场、主角卡放大 → ≈9.6 主角卡全屏 + 文案 → ≈11.1 片尾 Logo（≥3.6s）。
所有 ≈ 时间都吸附到最近的拍子。
