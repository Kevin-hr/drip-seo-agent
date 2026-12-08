# 网红开箱素材剪辑与封面手册

2026-12-08 由真实交付验证后固化。适用于自有网红拍摄的开箱/试穿/介绍视频，用于店铺商品区展示。

## 1. 铁律判定（先做，不可跳过）

按用户级 MEMORY.md 铁律 #1 的例外条款：

- **自有网红开箱素材**：原片自带的烧录口播字幕允许保留，不再整体拒绝源片。
- **第三方 / 采购 / 来源不明素材**：仍然整体拒绝，不产出任何成品。
- 任何情况下禁止新增：硬字幕（`drawtext`/`subtitles`/`ass`）、软字幕轨、独立字幕文件、转写/翻译/CC。
- `subtitle_streams==0` 只查独立轨；烧录字幕必须靠全时长联系表目视发现。verify 通过不等于字幕合规。

判定来源不明时，问用户一次，不擅自适用例外。

## 2. 三段式剪辑结构（用户明确标准）

不可只交纯产品无脸短版。成品必须含网红口播：

| 段 | 内容 | 时长要求 | 音频 |
|----|------|----------|------|
| 开头 | 网红对镜头口播，主题相关 | ≥ 3 秒 | **必须保留**（不可 `-an`） |
| 中间 | 产品特写（球衣背面/正面/细节），无人脸 | 依素材窗口 | 可静音 |
| 结尾 | 网红对镜头口播，**含推荐商品环节**（buy from / check out 店铺名） | ≥ 3 秒 | **必须保留** |

口播段音频用 `ffmpeg -af volumedetect -f null -` 确认非静音（均值应 > -30dB）；静音口播段无意义。

### 拼接命令模板

三段用 `split/asplit + trim/atrim + concat`，一次完成视频与音频拼接：

```bash
FFMPEG -i SOURCE.mp4 -filter_complex \
"[0:v]split=3[v1][v2][v3];[0:a]asplit=3[a1][a2][a3];\
[v1]trim=start=S1:end=E1,setpts=PTS-STARTPTS[vs1];\
[v2]trim=start=S2:end=E2,setpts=PTS-STARTPTS[vs2];\
[v3]trim=start=S3:end=E3,setpts=PTS-STARTPTS[vs3];\
[a1]atrim=start=S1:end=E1,asetpts=PTS-STARTPTS[as1];\
[a2]atrim=start=S2:end=E2,asetpts=PTS-STARTPTS[as2];\
[a3]atrim=start=S3:end=E3,asetpts=PTS-STARTPTS[as3];\
[vs1][as1][vs2][as2][vs3][as3]concat=n=3:v=1:a=1[vc][ac];\
[vc]scale=1080:1920:flags=lanczos,setsar=1[vout]" \
-map "[vout]" -map "[ac]" \
-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p \
-c:a aac -b:a 128k -movflags +faststart OUT.mp4
```

### 窗口定位流程

1. 全时长联系表（每秒一帧）识别三类窗口：口播段（人脸+字幕）、产品段（无脸+球衣完整）、推荐段（结尾口播含店铺名）。
2. 对产品段做 0.25s 密集抽帧，找无字幕、无脸、球衣最完整的连续区间。
3. 对开头/结尾口播段做 0.5s 密集抽帧，逐格写出字幕文字，确认主题与推荐内容。
4. 拼接后抽 6–8 帧逐段验证，确认无断裂。

实际案例（Ronaldinho 2002，40.17s 源）：
- 开头口播 0.5–4.0s（3.5s）
- 产品特写 7.5–17.0s（9.5s）
- 结尾推荐 34.5–40.0s（5.5s）
- 成品 18.5s，AAC 音频，字幕轨 0

## 3. 平台版本规则

先核对源画幅，再决定输出哪些版本：

- **源为 16:9**：可输出 YouTube 16:9 + TikTok 9:16 + Ins 1:1。
- **源为非 16:9（9:16 / 1:1 / 其他）**：铁律 #2 禁止输出 YouTube 16:9，不得用模糊填充/加边/拉伸伪装。只输出 TikTok 9:16 与 Ins 1:1 两个版本。
- 竖版转 Ins 1:1：用 `scale=1080:1920,crop=1080:1080:0:420`，中央裁切保留主体。

## 4. 四尺寸商品封面

交付视频时一并输出 9:16 / 3:4 / 4:3 / 1:1 四种封面。

### 取帧

对产品窗口做 0.25s 密集抽帧，找**烧录字幕消失的瞬间**。烧录字幕常压在球衣号码上，带字幕帧不可作封面。实际案例：11.3–12.2s 有字幕 "looked fun"，12.5s 起消失，取 12.5s。

### 裁切方案

| 比例 | 方案 |
|------|------|
| 9:16 | 原帧等比放大（竖源原生比例，无需裁） |
| 3:4 | `crop=540:720:18:120` 后放大到 900×1200 |
| 4:3 | 号码纵向跨度常接近 480px，直接裁 432px 高会截断。改用完整球衣缩至 648×900 居中，两侧用原图球衣纹理延伸填充，输出 1200×900 |
| 1:1 | `crop=576:576:0:80` 后放大到 1000×1000 |

4:3 的纹理延伸用 ffmpeg 实现：

```bash
FFMPEG -i base.png -filter_complex \
"[0:v]scale=648:900:flags=lanczos[fg];\
[0:v]scale=1200:900,pad=1200:900:0:0:white[bg];\
[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1" \
-q:v 2 cover_4x3.jpg
```

### 验证

四张拼成总览板（统一高度 `pad` 后 `hstack`），逐张目视确认：商品完整、无脸、无字幕、无水印、构图合理。

## 5. 交付目录结构

```
<平台交付根>/<Product>_<date>/
├── <Product>_TalkShort_TikTok_9x16.mp4   主推：口播三段版
├── <Product>_TalkShort_Ins_1x1.mp4
├── <Product>_Short_TikTok_9x16.mp4        可选：纯产品短版
├── <Product>_Short_Ins_1x1.mp4
├── <Product>_TikTok_9x16.mp4              可选：完整源片版
├── <Product>_Ins_1x1.mp4
├── covers/
│   ├── <Product>_Cover_9x16.jpg
│   ├── <Product>_Cover_3x4.jpg
│   ├── <Product>_Cover_4x3.jpg
│   ├── <Product>_Cover_1x1.jpg
│   └── COVERS.md
└── DELIVERY.md
```

DELIVERY.md 必须写明：三段结构与各段时间点、音频状态、字幕例外依据、封面取帧秒数、平台版本取舍原因。
