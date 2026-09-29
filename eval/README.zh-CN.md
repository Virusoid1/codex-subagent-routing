# 本地子代理用量评估

[English](README.md) | 简体中文

`subagent_usage.py` 是独立、只读的本地 Codex 统计脚本。它区分主代理与子代理（包括更深层的子代理），按运行上下文中的模型和推理强度归属响应并统计用量。不联网、不调用模型，也不修改路由策略、配置或会话。

此目录属于仓库工具，不包含在安装技能或分发快照中。

## 从用量到路由改进

通用技能的[评估流程](../skills/codex-subagent-routing/references/evaluation.md)将这些报告与明确的任务验收、返工和完整成本记录结合。可把[结果记录模板](../skills/codex-subagent-routing/assets/task-outcome.example.json)复制到被忽略的 `eval/reports/`，只有取得真实证据后才替换其合成模板标记和未知字段。这是由代理执行的评估流程，不是新增 CLI 命令或自动策略写入器。

当前采集器只读取 Codex 记录。Claude Code 可按同一套任务级方法评估，但必须另行提供证据；本脚本尚不读取 Claude 日志。比较时保持任务可比，保留失败尝试和父代理修正成本；用量占比本身不能作为升降模型的依据。

## 运行

需要 **Python 3.10+**，运行时只依赖标准库。从仓库根目录执行：

```sh
# 按上海时间统计今天；省略 --timezone 时默认为 UTC。
python eval/subagent_usage.py --timezone +08:00

# 指定一天，默认排除主代理。
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00

# 日期范围：包含起始日，不包含结束日。
python eval/subagent_usage.py --start 2026-09-27 --end 2026-09-30 --timezone +08:00

# 查看所有代理类别，或筛选指定模型。
python eval/subagent_usage.py --timezone +08:00 --scope all
python eval/subagent_usage.py --timezone +08:00 --scope root
python eval/subagent_usage.py --timezone +08:00 --model gpt-6-luna --model gpt-6-sol
```

输入目录优先使用 `CODEX_HOME`，其次为 `~/.codex`；可用 `--codex-home PATH` 指向另一个安装目录或留存数据集。脚本选择数字版本最高的 `state_<version>.sqlite`。不支持的结构会明确报错，不会静默改读旧索引。

时区支持 `UTC`、`+08:00` 等固定偏移，以及系统具备时区数据时的 IANA 名称。Windows 下使用固定偏移不需要安装 `tzdata`；涉及夏令时时应使用具备时区数据的 IANA 名称。

## 导出与筛选

```sh
# 创建新报告，不覆盖已有文件。
python eval/subagent_usage.py --timezone +08:00 --format json --output eval/reports/today.json
python eval/subagent_usage.py --timezone +08:00 --format csv --output eval/reports/today.csv

# 生成对比主代理与子代理的交互式离线图表。
python eval/subagent_usage.py --timezone +08:00 --format html --output eval/reports/agents.html

# 初始显示不含缓存输入的 tokens，并按推理强度拆分。
python eval/subagent_usage.py --timezone +08:00 --format html --metric tokens --show-effort --output eval/reports/agents-effort.html

# 增加响应 ID、线程 ID、线程分组和输入指纹。
python eval/subagent_usage.py --timezone +08:00 --format json --details --output eval/reports/today-details.json

# 只输出指定线程及其后代。
python eval/subagent_usage.py --timezone +08:00 --root-thread THREAD_ID --format json --details

# 固定事件截止时间，用于对比报告。
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --as-of 2026-09-29T20:10:04.455593+08:00

# 索引更新时间可能滞后时，读取所有已索引日志。
python eval/subagent_usage.py --date 2026-09-29 --timezone +08:00 --scan-all --strict
```

JSON 包含总计、代理类别分组、模型与推理强度分组、每日分组、诊断和覆盖说明。代理类别汇总会去重活跃线程，不因线程换模型而重复计数。`--details` 增加响应、线程明细，仅支持 JSON。CSV 输出模型与推理强度分组，覆盖诊断写到标准错误流；字符串中的电子表格公式前缀会被转义。

终端表格、JSON、CSV 默认 `--scope child`，包含所有后代层级。**HTML 默认 `--scope all`**，同时统计主代理和子代理。显式指定的 scope 始终优先。`root` 只选择明确识别的主代理；`all` 也展示类别未知的线程。`--root-thread` 限定子树后仍应用 scope 筛选。用于筛选的线程 ID 可以从详细 JSON 报告取得。

### 交互式 HTML 对比

用现代浏览器打开生成的 `.html` 文件即可。数据、JavaScript 和样式全部内嵌，支持离线使用，不需要网页服务器或图表库。报告是生成时的固定快照；需要刷新时，用新的输出文件名重新执行命令。

- **主代理、子代理各一根堆叠柱**，并排使用同一个零起点纵轴。柱高表示真实总量，不会各自归一化成相同高度。
- Measure 下拉框可切换有记录的响应次数、不含缓存输入的 tokens，以及包含缓存输入的总 tokens。命令行初始值分别为 `--metric responses`、`--metric tokens` 和 `--metric total-tokens`。
- **Show reasoning effort** 开启时按“模型 + 推理强度”拆分色块；关闭后，在每个代理类别内合并同一模型的所有推理强度。这只影响图表展示，不修改模型实际推理配置。
- 同一模型在两根柱子中保持同色，推理强度采用同色不同深浅。悬停、键盘聚焦或点按色块可查看准确数量及柱内占比。明细表列出所有色块，包括太小而无法在柱内标注的部分。
- 图中同时展示各代理类别占已分类总量的比例、子代理与主代理总量的比值，以及去重后的活跃线程数。不同占比的分母会在旁边明确标注。
- 被显式 scope 排除的类别显示 **Not included**，不会假装成测得的零。归属未知的用量单列提示，不放入两根柱子；覆盖缺口也保持可见。
- **Save chart as SVG** 导出当前绘图区；HTML 本身保留交互控件和完整明细表。

HTML 仅内嵌聚合元数据，即使 Python 渲染函数收到的是详细报告，也不会嵌入线程 ID、响应 ID、价格或源路径。模型标签按文本处理，内嵌 JSON 经过转义，不能通过标签注入可执行内容。

`eval/reports/` 被 Git 忽略。导出仅包含元数据，不复制提示词、消息、推理正文、命令输出、凭据或项目路径。详细报告含关联 ID，分享前应确认确实需要分享。脚本拒绝将报告写入 Codex home 或任何索引日志路径（包括已经缺失的日志），其他路径采用独占创建，防止覆盖。

## 指标口径

| 指标 | 含义 |
| --- | --- |
| `responses` | 时间窗口内具有有效逐次用量的不同 `response_id` 数量 |
| `active_threads` | 有选中响应的不同线程数；复用同一子代理仍算一个线程 |
| `new_threads` | 窗口内创建的线程，按首次可归属的上下文分组；没有响应的线程也可能计入 |
| `observed_route_changes` | 明确上下文之间模型或推理强度的变化，不代表失败或升档 |
| `compaction_responses` | 由 `compaction_response_id` 明确关联的压缩响应，已包含在响应和用量总计中 |
| `tokens_excluding_cached_input` | `total_tokens - cached_input_tokens`，可与不含缓存输入的看板对账 |
| `estimated_cost` | 使用用户提供价格的估算；任一响应未计价则为 `null`，不代表实际账单 |
| `known_estimated_cost` | 已计价响应的小计，配合 `priced_responses` 查看，不代表部分计价组的完整成本 |

输入 tokens 已包含缓存输入，输出 tokens 已包含推理 tokens，不能再重复累加。JSON、CSV 保留原始用量分项。同一线程换模型后可能出现在多个模型行，分组的活跃线程数不能直接相加；总计会去重。新建线程数与响应次数的分母不同。

脚本不会据此推断 HTTP 重试数、成功派发数、验收质量、一次完成率、父代理返工或成本节省。多次跟进同一个子代理不等于多次新建派发。调用比例用于诊断，不作为路由配额。

## 证据与完整性

脚本只以只读文件方式打开源索引及其 WAL，复制到 Codex home 之外的独立系统临时目录，然后再次读取源文件，核对元数据与内容哈希。SQLite 只打开核验后的副本，检查完整性，再通过只读事务读取 `threads` 和 `thread_spawn_edges`（`mode=ro`、`query_only=ON`）。尚在 WAL 中的已提交数据仍会纳入，SQLite 不会在源目录创建或修改 WAL、共享内存文件。临时副本包含索引元数据，并在操作退出时清理。

索引持续变化时，最多尝试三次后明确报错；存在回滚日志时也会报错，避免读取不安全或不完整的状态。可在索引空闲时重试，或使用同时保留数据库及 WAL 的副本。索引的 source 字段和日志 `session_meta` 可补全父子边。未知祖先、多个父节点和循环关联会保持可见，不会被当作主代理。

每个候选日志在读取前固定字节边界，并对读取的前缀计算哈希。先收集上下文与响应元数据，再通过 **线程 ID + turn ID** 关联 `token_usage_record` 和 `turn_context`，支持用量先于上下文出现的情况。不使用线程当前模型覆盖历史归属；冲突上下文保留为未知；冲突的重复响应被排除。继承历史中属于其他线程的响应不会在当前线程再次计数。

早于线程创建时间、或明确属于其他线程的上下文，不参与模型归属、初始模型分组和路由变化计数。创建时间优先来自索引，缺失时使用匹配的 `session_meta.timestamp`。子代理或类别未知的线程若没有创建时间边界，只有明确匹配的上下文所属线程 ID 才能确认归属；否则记为 `unverified_context_ownership`，覆盖状态为 partial。`inherited_contexts` 只记录被排除的继承历史，本身不会造成 partial。

`context_model` 表示本地运行上下文中的模型。请求的模型、运行上下文和网关实际提供的后端是不同证据；脚本不独立证明网关实际模型。逐次用量记录只能统计有记录的响应，没有对应记录的失败或重试需要服务方、网关的证据。

默认先利用索引创建、更新时间筛选候选日志，再按每条事件的实际时间过滤；`--scan-all` 不依赖这些时间提示。两种模式都只覆盖**本地索引中的 Codex 日志**，不包含未索引日志、其他客户端、直接 API 调用或只有远端记录的会话。归档线程只要索引日志可读，也会纳入。

旧 `token_count` 是累计或通知记录，不会被累加为请求数。仅有旧格式的线程会使覆盖状态变为 partial。缺失或不可读日志、未完整写入的尾行、非法用量、缺失响应 ID、未知上下文、祖先关系未解决都会报告。诊断针对输出筛选前读取的候选数据，限定模型或子树不会隐藏采集中的其他问题。

`complete_for_indexed_candidates` 仅表示本次扫描支持的记录未发现缺口，不代表与整个账号账单完全一致。活动文件可能继续变化，逐文件字节边界和 `--as-of` 明确读取范围，但不构成整台电脑的原子快照。可重复审计应保留输入副本，并使用详细指纹核对。

退出码：

- `0`：已生成报告；未启用 `--strict` 时仍需检查覆盖状态。
- `2`：参数错误、不支持或无法稳定捕获的索引、输入不可访问或输出失败。
- `3`：报告已生成，且 `--strict` 检测到覆盖缺口。

## 可选价格估算

用 `--prices PATH` 提供自己的模型价格 JSON。所有价格必须采用同一币种，单位为每百万 tokens。以下模型名和价格仅为虚构示例：

```json
{
  "example-model": {
    "input": 1.0,
    "cached_input": 0.1,
    "output": 2.0
  }
}
```

公式为 `(未缓存输入 × 输入单价 + 缓存输入 × 缓存单价 + 输出 × 输出单价) / 1_000_000`。缺失模型价格时保持未知。非零缓存写入用量也保持未计价，因为当前版本不假定缓存写入的计费规则。脚本不会自动查询价格。

## 开发与验证

测试只使用合成 SQLite 和日志，不读取真实 Codex home：

```sh
python -m pip install -r eval/requirements-dev.txt
python -m pytest eval/tests -q --ignore=eval/tests/test_usage_browser.py --cov=usage_data --cov=subagent_usage --cov=usage_html --cov=index_snapshot --cov-report=term-missing --cov-fail-under=80
node --test eval/tests/chart.test.cjs
```

测试覆盖主子代理区分、嵌套、跨天、复用、上下文继承/延迟/冲突、子树筛选前的诊断、去重、压缩、索引滞后、旧格式、损坏记录、隐私、价格、CSV/HTML 转义及输入输出保护。关闭和活动状态的 WAL 测试验证已提交的用量元数据被保留，源文件哈希与文件集合不变。捕获测试还覆盖并发提交、检查点、有限重试失败和临时文件清理。Node 测试只依赖内置模块，检查图表聚合、共同纵轴、推理强度分组、token 口径、空数据和极小色块。

可选浏览器测试验证离线页面、控件切换、SVG 实际柱高比例、手机布局、键盘聚焦、SVG 下载和不可信标签。未安装 Playwright 或 Chromium 时会跳过这些测试，不影响统计脚本运行。启用方法：

```sh
python -m pip install -r eval/requirements-browser.txt
python -m playwright install chromium
python -m pytest eval/tests/test_usage_browser.py -q
```

解析器依据 2026-09-29 观测到的元数据结构实现。Codex 内部日志格式可能变化；出现新宿主证据时，应同步更新测试数据和解析规则。运行此工具不需要付费模型试验。
