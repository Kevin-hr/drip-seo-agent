# 每天 11:00 的真实续跑

工作目录：`C:/Users/52648/Documents/GitHub/drip-seo-agent`。本任务只服务 StockxJersey 球衣商品的 Google 获客和真实购买入口。

1. 先读 AGENTS.md、PROGRESS.md、BLOCKED.md。运行 `node outputs/stockxjersey-index-audit-20261015/audit.mjs report`。不可用历史成功、模拟数据、地图提交数替代当前逐页检查。
2. v1 固定清单是 inventory-frozen.json（4166 URL）；来源见 public-inventory-freeze.json。新发现 URL 在 inventory-next.json；保持版本与分母分开。后台导出包括商品、分类、普通页面、营销专页、商品标签、博客及 301 规则。不得删除零关联标签来提高覆盖率。
3. 先查询 GSC Wizard get_inspection_quota。用 `node outputs/stockxjersey-index-audit-20261015/audit.mjs pending 25` 选v1未完成 URL；v1清空后使用同脚本的 `pending-next 25` 检查下一版。每批最多25条，串行执行 bulk_inspect_urls，避免并发挤占属性限额。将完整工具返回及 checkedAt 保存为 gsc/ 下新的 JSON 文件；每批 report。失败、跳过、不完整返回不计成功。配额不足停止检查，保留队列；发生限流先停止批次，延后重试仍受限则保留待检下次继续，不循环冲击。收尾重新读实时quota，提交槽位、实际请求、成功结果、配额用量分别记账，不能按提交数推断额度耗尽（10月17日限流停止时实际还剩19）。出现模糊工具错误时，先分页读取 list_url_inspections 保存到 history/，对账后再重试，防止重复扣配额。
4. 网页原始证据为 web/ 下的 gzip HTML、web.jsonl 中的请求时间、状态和 SHA256。robots-raw.json 是本轮站点规则。跨会话需重新核实规则；只重试失败、修改、新增页面。先用 web-access skill 检查浏览器代理、创建自己管理的后台标签；运行 `node outputs/stockxjersey-index-audit-20261015/audit.mjs crawl TARGET_ID`，TARGET_ID 必须由本轮真实创建返回。不要复用已失效标签。限流时停止当前请求批次并延后，不循环冲击站点。
5. 若源网页请求失败，独立网页审核证据见 web-failure-independent-audit.json。已确认部分 301 循环；HTTP429 与循环分别记录，不把错误页里的 noindex/canonical 缺失当成目标页面配置。
6. 后台写入前重新读取目标实体与精确规则。redirect-repair-plan.json 是开工时的准备方案；其中14项现已执行，后台从934到920，且14/14公开页面实体、canonical与HTTP复核通过，见repair-backend-verification.json、repair-public-verification.json。不要再次执行修复删除脚本，不要批量删除52组缺少安全目标的旧规则。其余写入仍需写前备份、真实结果和复核；不编造商品ID、标题、价格。
7. 原云任务 ID 6ad08e6d18348191b196cb8adc46feba 已暂停；原配置与暂停证据分别在 original-chatgpt-task.json、original-task-paused.json。本地 heartbeat ID stockxjersey 已创建为每日11:00，同一聊天续跑。若任一任务状态变化，先核对，避免双跑。
8. 输出完整 URL 台账、异常动作清单和覆盖率，区分 v1、下一版与 Google 收录率。只有后台差异解释完、每条 URL 有有效网页及 Google 结果、待检/失败/跳过为0才可宣称该版本100%覆盖。Google 决定收录，不能保证全站收录。
9. 10月18日当前来源指针source-current.json指向refresh-20261018/，报告对账使用此目录而非覆盖历史导出；inventory-supplemental.json保存新来源URL，report合并至next且保留旧候选。后续刷新以新的日期目录保存，再更新指针/补充来源；后台切hash后必须确认真实组件、实体字段、总数/唯一ID与站点，不能把旧keep-alive商品表当分类或内容表。网页links若为对象需取href再写入web.jsonl，排除probeOnly；错误页只记HTTP/跳转真实证据，不用错误模板canonical/noindex推断目标配置。
10. 10月18日Arsenal规则536694662367005已经删除并验证，勿再次运行修复脚本或重删其他规则。最新后台修复证据为refresh-20261018/arsenal-repair-backend-verification.json，921条保留；今日商品/标签地图提交已保存gsc-sitemaps-submitted.json，未改内容不再重复提交。运行前也检查runs/最近文件状态和更新时间，已有source_refresh_running或running阶段时不重复启动。
11. 10月18日11点续跑已使Google首次队列清零，见runs/completion-check-20261018-1100.json；15条修复复核另存gsc/recheck-repaired-20261018-1100.json，不算新增唯一URL。后续pending和pending-next都为空时，先核对当天真实来源变更与网页异常，再按maintenance-due.json实际nextGoogleCheckAt到期候选或已确认修改/上线修复选择Google复核，最多25一批。未变非PASS结果默认7天后复核是本任务减少无效重复的执行口径，不是Google更新承诺；新的内容/规则修改优先并可提前。每次复核仍保存完整原始返回、实际checkedAt，并更新到期日期。不得每日重跑全部4754条，也不把4357个非PASS到期候选当成未完成首检。整轮100%验收仍受网页有效性、来源差异和异常整改条件约束。

当前没有请求用户执行命令；可由本聊天直接继续。不得以文档写完冒充检查完成。

10月20日用户要求恢复之后的接手真源：runs/20261020-recovery.json。连接已恢复，source-current已切refresh-20261020/，新博客与博客分类地图必须包含在来源对账内。当前4802条（v1 4166、next636）网页/Google证据已齐；上午2条网页待证已解除，6个历史非200之外另有斜杠营销变体与博客分类2个嵌套相对路径404，共9项需处理。incremental-public-expired-target.json仅是过期标签失败记录，未入成功证据；重试后真实原文在incremental-public-checks.json及pass2文件。继续使用新创建的真实target，勿复用已经关闭的FD1/EED标签。上午11点失败记录保留为历史，不应再当作当前仍断连。

10月20日接手补充：先读runs/20261020-1100.json和refresh-20261020/BLOCKED.md。来源指针仍是10月18日；Google历史新观察URL已进next但2条网页待证，另1个分页查询单列范围候选。恢复浏览器后优先补这些网页和真实后台对账，不重复它们已有的Google检查。若浏览器仍不可用，记录当前来源未知与待取证，不伪造“无新增/无变化”。latest-run-note.md是报告当前运行说明，应随实际运行更新并保留历史日期；不要把10月18日修复/导出写成今天完成。
