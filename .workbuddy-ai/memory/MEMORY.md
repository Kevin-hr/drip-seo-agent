# 项目长期记忆（curated）

> 2026-11-21 neat-freak 整理。逐日日志见同目录 `YYYY-MM-DD.md`；本文件只放跨会话稳定事实，不放流水账。绝对时间，不写"今天/最近"。

## 项目身份与优先级
- 本仓库服务两个真实站点：dripsneakers.org（主业）与 stockxjersey.com（2026-10-13 新增，Facebook 投流方向）。订单、成本、流量分开核算，不混算。
- 优先级入口：`C:/Users/52648/Documents/SecondBrain/T0-decisions/revenue-focus-30days-2026-10-13.md`（T0-003，30 天收入优先，decided 2026-10-13，review_date 2026-11-12）。复核日已过、未自动恢复旧任务；重启须用户明确决定。
- AGENTS.md 是执行规则手册，不是变更日志；不写"X 起 Y 上线，详见 docs/Z.md"式历史叙事。

## 验收红线（反复踩过，勿违）
- CMS 页面发布 / 本地模拟通过 ≠ MCP/Bridge 接口已实现、真实流量/订单/利润。分类 Bridge 接口仍 deferred；服务存活见 LOCAL-RUN.md。
- 商品评价：无真实客户原文 + 订单关联 + 公开授权 + 评分/日期，一律 `HOLD_NO_CUSTOMER_EVIDENCE`；不写店铺后台、不当真实评价发布。用户提供的 30 条模板文案不可替代客户原文。
- 全局视频铁律 #1：禁止新产生/新增任何字幕（硬字幕/软字幕轨/独立字幕文件）。**2026-12-08 用户正式写入例外**：自有网红开箱/试穿/介绍视频原片自带的烧录口播字幕允许保留，不再整体拒绝；但不得新增字幕、不得转写/翻译、不得生成独立字幕文件。非自有网红/来源不明素材仍整体拒绝。详见用户级 MEMORY.md 铁律 #1。画面内烧录字幕 ffprobe 查不到（subtitle_streams==0），verify 会误判通过，须全时长联系表目视筛查判断来源类型；不得用 crop/delogo 抢救。
- 全局视频铁律 #2：YouTube 16:9 版本仅当源素材原生 16:9 时允许输出；非 16:9 源禁止用模糊填充/加边/拉伸/裁切补边伪装成 16:9，须按源原生比例交付或留空说明。详见用户级 MEMORY.md 铁律 #2（2026-12-08 生效）。
- 全局封面铁律 #3：**商品详情页（PDP）图片/视频封面，人脸优先于产品**；有清晰网红人脸帧优先于纯产品帧。固定比例容器（如 1083×945）以 cover（居中裁、不变形）为主推，contain-white 为备选。场景区分：PDP 封面人脸优先；社媒切片 9:16 主封面仍偏好无脸纯产品。详见用户级 MEMORY.md 铁律 #3（2026-12-08 生效）。
- 真实店铺写入须本次会话授权 + 新鲜商品证据；不虚构 SKU、凭据、分析或财务基线。
- Verify 完整性阈值要区分单产品（5 段）与双产品（6 段）；批量派发前 manifest 写绝对路径，并发 ≤4 避免 429。

## StockxJersey 媒体资产约定（项目外目录）
- **2026-11-24 二次归类后的现行布局**（media 初衷只放视频）：
  - 视频：`C:/Users/52648/Documents/stockxjersey/media/video/`，下分 `01_开箱-自有`、`02_开箱-网红`、`04_切片交付-成套`、`05_项目原片`、`_work`；管理目录 `media/_quarantine/`、`media/_backup_files_before_organize_20261124/`。
  - 图片：`C:/Users/52648/Pictures/stockxjersey/`（**不是** stockxjersey/picture，也不是 media/）。QC 图片及备份、竖版画布均在此：qc/、qc_backup_20261121/、qc_backup_before_order_20261121/、qc_backup_before_rotate_20261121/、qc_vertical_9x16/（作废）、qc_vertical_9x16_upright/（现行）。
  - 成套视频交付一律在 `media/video/04_切片交付-成套/`（deliverables*/slices_out/_rejected_burned_subtitles），整体保留不拆散；批次工作文件（manifest、决策记录）在 `media/video/_work/_batch/`。
  - 文档/脚本分流：xlsx/md→本仓库 `reports/from-media`，py→`scripts/from-media`，字幕/凭据→`media/_quarantine/`（不交付）。
  - 大目录移动脚本必须幂等且防重复执行：沙箱升级曾导致 `organize_media_v2.py` 重跑，`prove/` 出现多层嵌套，多余副本隔离在 `media/video/_work/_dup_quarantine/`（未删除）。
- QC 图片 44 张（42 商品图 + 2 订单截图）：命名 `商品全名 - 视角.jpg`；清单在本仓库 `reports/qc-*-20261121.csv`（仓库侧路径未变）。
- **原地旋转（只旋转、不改其他参数）**：2026-11-21 已把 42 张商品图转正，脚本 `scripts/qc_rotate_upright.py`，清单 `reports/qc-rotate-upright-20261121.csv`。2 张订单截图保留横版。
- **竖版 9:16 画布（重建尺寸/留白）**：`Pictures/stockxjersey/qc_vertical_9x16_upright/`（44 张 1080×1920 JPG + zip），脚本 `scripts/qc_vertical_upright.py`；第一版 `qc_vertical_9x16/` 仅加白边、未纠正朝向，已作废。
- 朝向判定口径：文字自下而上读 → 领口在左 → `rotate(-90)`；自上而下 → 领口在右 → `rotate(90)`；领口在下 → `rotate(180)`。缩略图 <250px 判断不可靠，须大图逐张核对。

## 已固化能力
- 用户级 skill `ecom-video-slices`（`C:/Users/52648/.workbuddy-ai/skills/ecom-video-slices/`）：球衣视频切片 9 件套，零新增字幕；背号窗口逐帧确认。封面按场景区分：社媒切片 9:16 主封面无脸，PDP 封面人脸优先（铁律 #3）。分发包 `C:/Users/52648/Documents/stockxjersey/skill-packages/ecom-video-slices.zip`（自包含、可直接发给同事）。
- **网红开箱素材剪辑标准（2026-12-08 用户明确）**：不可只交纯产品无脸短版——开头口播 ≥3s + 产品特写 + 结尾口播 ≥3s（含推荐商品环节如 buy from StockXJersey）；口播段须保留音频（`volumedetect` 非静音），不可 `-an`。三段用 `split/asplit + trim/atrim + concat` 拼接。全时长联系表先定位无脸产品窗口（如 Ronaldinho 2002 为 7.5–17s）与口播窗口。详见 `2026-12-08.md`。
- **Cloudflare / JS 渲染商品页取图（2026-11-24～26 多次验证）**：curl/WebFetch 直取商品页多会 403；Playwright + 本机 Chrome（`executablePath` = `C:/Program Files/Google/Chrome/Application/chrome.exe`，避开缺失的 headless shell）渲染后读 `document.images` 再取 CDN 原图，已用于 uksoccershop、stockxjersey 自有站、footballpatchking、theboutiquesoccer。要点：① 系统代理 `127.0.0.1:51606` 会令部分站 `ERR_TIMED_OUT`，启动加 `--no-proxy-server`、下载用 `curl --noproxy '*'`（2026-11-26 theboutiquesoccer）；② 只按图库容器 class 过滤，排除 `product-card`/推荐图/视频缩略图，且"全部主图"必须渲染后判断，curl HTML 源码只见首图；③ CDN 文件名可能与商品不符（Pedri 图含 lamine_yamal），以容器归属+目视为准；④ `.webp` 后缀可能实为 JPEG，按 `PIL.format` 判断后改后缀即零重压缩。虚拟桌面授权方案已弃用。详见 `2026-11-24.md`、`2026-11-25.md`、`2026-11-26.md`。

## 批量视频（56 条）最终状态（decided 2026-11-21；2026-11-26 核对）
- 输出根 `C:/Users/52648/Documents/stockxjersey/media/video/04_切片交付-成套/deliverables_auto/`（2026-11-24 归类前在 `media/deliverables_auto/`，旧路径已失效）。manifest 在 `media/video/_work/_batch/manifest.json`，状态：USABLE 47 / REJECTED 7 / SKIP 2。
- **47 套可直接使用**（用户 2026-11-21 确认）。2026-11-26 实测现存 46 套：V001（`root__01_Real_Madrid_2627_Home_Player_Version___e72e3e`）及其源片在 media 树中均已不在，原因未知；同名成品仍在 `video/04_切片交付-成套/slices_out/01_Real_Madrid_2627_Home_Player_Version_Enhanced/`。其余 46 套与 manifest 一一对应、240 个 mp4 全部 0 字幕轨。
- **7 条历史弃用**（2026-11-21 因烧录中文字幕整体弃用）：V003/V047/V049/V050/V054/V055/V056；产出隔离在 `video/04_切片交付-成套/_rejected_burned_subtitles_20261121/`（未删除，可逆），决策记录 `media/video/_work/_batch/DECISION_burned_subtitles_20261121.md`。2026-12-08 铁律 #1 写入自有网红素材例外后，若这 7 条属自有网红开箱素材，弃用不再是拒绝依据；恢复须用户明确指定。
- **2 个 SKIP**：V004（509B 坏文件）、V044（11 分钟 SEO 录屏、无产品）。
- 两批并存且来源不同：`slices_out/`（2026-11-17/18，50 源）与 `deliverables_auto/`（2026-11-21，56 源）是独立批次，非重复交付；内容有重叠源片，不要混算数量。
- 另有两次独立单源交付也在 `video/04_切片交付-成套/`：`deliverables_kids2627_20261124/`（三件童装）、`deliverables_gracebarca_20261125/`（双球衣试穿）；各含完整 9 件套 + `_render_report.json`。它们不属于 56 条批次，勿混入统计。

## 待用户决定（无法自动判断）
- V001 成品/源片缺失：是否需要从 `slices_out/` 回填或重做 `deliverables_auto/` 的 V001 一套（现 46 套 vs manifest 47 套）。
- uksoccershop Raphinha 11 Third（p-529846，2026-11-21/22）下载未完成——原受阻于 Cloudflare，现已有可用方法（见「已固化能力」Playwright+Chrome），待用户确认是否补做。Kvaratskhelia 7 儿童款已于 2026-11-24 用该方法下载完成。详见 `2026-11-22.md`、`2026-11-24.md`。
