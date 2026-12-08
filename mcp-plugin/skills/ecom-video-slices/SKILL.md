---
name: ecom-video-slices
description: 从已有的竖屏电商实拍视频制作商品切片、混剪、外联短片、定制展示 GIF、评价关键帧或多尺寸封面。适用于开箱、试穿、商品合集和穿搭视频，例如“按之前的规格全部输出”“继续按照最新的规则执行”。零新增字幕；自有网红开箱素材的原片自带字幕按例外保留。
---

# 电商实拍视频切片

用户指定交付件时按其范围制作。要求整套时，按 [成品规格](references/asset-standard.md) 制作商品切片、Full Clean、混剪、外联短片、GIF、封面和评价关键帧。缺少第二件商品、开箱或正反面时，参考 [素材适配规则](references/adaptation-rules.md)，按实际画面命名并在交付时交代替代项。

**网红开箱素材**优先按 [网红开箱剪辑与封面手册](references/creator-unboxing-playbook.md) 执行：三段式结构（开头口播 ≥3s + 产品特写 + 结尾口播 ≥3s 含推荐商品）、口播段保留音频、平台版本按源画幅取舍、四尺寸封面（9:16/3:4/4:3/1:1）。

1. 用本地 Python 和 FFmpeg 探查素材。命令中的脚本路径相对于技能目录，可用绝对路径从项目工作目录运行。先核对源画幅、编解码、位深、色彩与时长。内置渲染预设是 8-bit H.264 SDR，只有符合项目保色要求时才可使用。HDR、高位深或元数据保留无法验证时，改走项目认可的保色流程；缺少可核实方案的交付件标为 HOLD。保留原片。
2. 用全时段接触表做视觉盘点。默认 6×6 网格，每页覆盖约 36 × 采样间隔秒；据源时长设置起点。记录各商品、开箱、清晰背号和叠字的边界。用连续帧复核选区，帧索引从零开始。禁止新增任何字幕轨、烧录字幕或屏幕文字；原片球衣印花、赞助商标、创作者水印及镜像方向照原样。关于画面内烧录字幕（像素混入、无独立字幕轨，ffprobe 查不到）：**自有网红开箱/试穿/介绍视频原片自带的口播字幕允许保留，正常剪辑交付**，不再整体拒绝该源；非自有网红素材或来源不明者仍整体拒绝、隔离已产出并上报。任何情况下都不得新烧录字幕、新增字幕轨、生成独立字幕文件或用 crop/delogo 抢救（会留模糊带且不彻底）。verify 的 subtitle_streams==0 只查独立轨，不代表画面无字幕。
3. 将 [计划模板](assets/plan.example.json) 复制到工作目录，填写源文件绝对路径和选区。混剪段用起止秒，切片用起点和时长。整套默认混剪 25 秒、外联 15 秒；计划段长之和与成片都须满足各自目标。**封面选取按场景区分**：社媒切片 9:16 主封面偏好无脸纯产品帧；商品详情页（PDP）封面则人脸优先（详见 [PDP 封面规则](references/creator-unboxing-playbook.md) §5）。确认源画幅与目标适配后，以新目录渲染。
4. 独立复验成品。脚本检查时间和字幕轨；实际打开所有交付件检查画面上的字幕、商品可辨性和裁切，有音轨时试听。社媒切片主封面须亲眼确认无脸；PDP 封面须确认人脸清晰。报告实测时长、源素材限制和替代项。交付文件和验收记录按项目约定归档。

```text
python scripts/pipeline.py probe "<source>"
python scripts/pipeline.py contacts "<source>" "<workdir>" --step 2 --starts 0,72,144
python scripts/pipeline.py frames "<source>" "<workdir>" 780,800,820 --cols 4
python scripts/pipeline.py render "<source>" "<plan.json>" "<outdir>"
python scripts/pipeline.py verify "<plan.json>" "<outdir>"
```

遇到短背号窗口、GIF 播放时长偏差或烧录字幕时，参考 [历史案例](references/lessons-learned.md)。

## 内置铁律（本 skill 自包含，无需外部规则文件）

- **字幕**：禁止新产生/新增任何字幕（硬字幕、软字幕轨、独立字幕文件、转写/翻译/CC）。例外：自有网红开箱素材的**原片自带**烧录口播字幕允许保留；第三方或来源不明素材仍整体拒绝。来源不明时问一次。
- **平台画幅**：源素材原生 16:9 才允许输出 YouTube 16:9 版本；非 16:9 源禁止用模糊填充/加边/拉伸/裁切补边伪装成 16:9，只输出 TikTok 9:16 + Ins 1:1。
- **PDP 封面**：人脸优先于产品；社媒切片主封面则偏好无脸产品帧。详见 [creator-unboxing-playbook.md](references/creator-unboxing-playbook.md)。

## 环境要求

需要 Python 3 + FFmpeg/ffprobe。脚本按以下顺序查找二进制：先 `~/.workbuddy-ai/binaries/` 内置路径，再系统 PATH。同事使用时确保 `ffmpeg`/`ffprobe` 在 PATH 即可；无第三方 Python 包依赖（仅标准库）。
