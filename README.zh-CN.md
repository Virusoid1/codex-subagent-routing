# Codex Subagent Routing

[English](README.md) | 简体中文

一个只负责选择 **模型与推理强度** 的 Codex 技能。适用于已经允许委派的子任务，以及任务所需能力或效果证据变化后的路由复核。

技能入口为 [SKILL.md](skills/codex-subagent-routing/SKILL.md)，按需读取 [能力测评参考](skills/codex-subagent-routing/references/benchmark-evidence.md)。按任务需要的具体能力比较候选模型，在验收质量、一次完成率、时延与总完成成本之间作取舍。总成本包含推理、工具循环、上下文交接、失败重试、父代理修改和复核。调用比例既不作为目标，也不作为优化观察指标。

| 主代理示例 | 允许的子代理组合 |
| --- | --- |
| Astra / `ultra` | Luna / `max`；Sol / `medium`、`high`、`xhigh`、`max`；Astra / `medium`、`high`、`xhigh` |
| Sol / `ultra` | Luna / `max`；Sol / `medium`、`high`、`xhigh`、`max` |

子代理不使用 `ultra`，Astra 子代理不使用 `max`。嵌套调用仍受直接父代理的模型上限约束：Astra 主代理派出的 Sol 也不能再派 Astra。其他主代理强度下仍使用同样的子代理范围，不修改主代理设置。

路由先识别决定任务成败的能力：按已知合同实现、理解仓库隐含语义、根据终端反馈诊断、科学与算法推理、事实可靠性，或长文本提取与综合。再比较相关候选的能力证据、推理强度收益、验收覆盖和实际成本。文件数量、只读、评审、架构等标签都不直接指定模型。

科学代码进一步区分两种工作：**已知算法实现**，按给定方法、假设和验收条件比较 Luna/max 与 Sol/medium、high；**需要推导算法**，先明确尚缺的递推关系、不变量、正确性论证、误差界或复杂度界，再按所需推理能力比较允许的模型与强度。推导不自动指定高档模型；运行几个测试也不能代替对算法假设与论证的检查。

例如，持续推导任务中，Sol/max 与 Astra/medium 在可接受预算内都可能合适：公开测评中前者的 SciCode 点估计较高，后者的终端任务、HLE 与事实可靠性点估计较高。应根据任务真正需要的能力选择；这些测评未直接区分实现与推导，也不保证差异能转化为实际工作收益。Luna/max 的低单价同样不意味着输出 token 更少或速度更快。

优先采用相同工作流的代表性验收证据，公开测评作为有日期、有模型强度和运行框架说明的参考。未测过的能力映射必须标为推断；不编造成功概率、综合权重或自动升档阈值。参考资料按需加载和复用，不为每次派发重复联网查询，不自动发起付费试验。

## 安装

需要支持本地技能的 Codex。实际派发还要求宿主提供子代理工具、显式模型与推理强度参数，并支持本技能选中的组合；无法确定调用方模型或有效参数时，技能会保留任务在调用方。无需 MCP、插件运行时或常驻服务。

从本仓库根目录运行下面一种安装方式，完整复制 `skills/codex-subagent-routing`，包括 `SKILL.md`、`references/` 和 `LICENSE`。依据 [OpenAI Docs：技能位置](https://learn.chatgpt.com/docs/build-skills)，新安装默认使用个人目录 `~/.agents/skills`。仅供某个项目使用时，可改为该项目的 `.agents/skills`。

Windows PowerShell：

```powershell
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath './skills/codex-subagent-routing').Path
$skillRoot = Join-Path $HOME '.agents/skills'
$target = Join-Path $skillRoot 'codex-subagent-routing'
if (Test-Path -LiteralPath $target) { throw "目标已存在，请先核对或备份：$target" }
New-Item -ItemType Directory -Path $skillRoot -Force | Out-Null
Copy-Item -LiteralPath $source -Destination $target -Recurse
```

macOS / Linux：

```sh
skill_root="$HOME/.agents/skills"
target="$skill_root/codex-subagent-routing"
if [ -e "$target" ] || [ -L "$target" ]; then
  printf '%s\n' "目标已存在，请先核对或备份：$target" >&2
  exit 1
fi
mkdir -p "$skill_root" && cp -R ./skills/codex-subagent-routing "$target"
```

如果当前宿主已从 `~/.codex/skills` 或自定义目录加载本技能，更新时沿用已确认的位置，修改上面的目标路径；不要再安装第二份同名技能。升级前保存本地修改，备份旧目录后再复制完整新目录，避免遗留旧文件。安装后在技能列表中确认名称；若未出现，重启 Codex 后检查。

## 在 AGENTS.md 中引用

建议将下面的入口规则追加到 Codex 的 `AGENTS.md`，让已获准的子代理工作统一使用该路由策略。技能正文保留在安装目录，`AGENTS.md` 只引用名称。

- 全局使用：`~/.codex/AGENTS.md`；设置了 `CODEX_HOME` 时，使用该目录下的 `AGENTS.md`。
- 项目使用：项目根目录的 `AGENTS.md`。

```markdown
## 子代理路由

对于已获准的 Codex 子代理工作，使用 `codex-subagent-routing` 技能选择模型、推理强度与交接上下文；遵守直接父代理上限和当前宿主工具合同。此规则本身不授权委派。
```

保留原文件中的其他规则。若同一层级有非空的 `AGENTS.override.md`，应更新实际生效的入口；它会优先于该层的 `AGENTS.md`。项目内更具体的规则也可能覆盖全局规则，详见 [OpenAI Docs：AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md)。修改后开启新会话核对加载情况。

## 使用

例如：`用 $codex-subagent-routing 为这个已允许委派的子任务选择模型和推理强度，并给出简短理由。`

输出为 `model / effort — 所需能力；相对相关候选的效果/成本理由；验收检查或不确定性`，保持简短。技能给出路由决策，调用方负责派发与执行。规划、DAG、队列、等待、取消、工作区、并发容量和验收流程均不属于本技能。

## 验证

### 安装文件一致性

在仓库根目录运行以下 PowerShell 命令，将 `$target` 改为实际安装目录。它检查完整文件集合与 SHA-256；缺失、多余或内容不同的文件都会报错。

```powershell
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath './skills/codex-subagent-routing').Path
$target = (Resolve-Path -LiteralPath (Join-Path $HOME '.agents/skills/codex-subagent-routing')).Path
function Get-PackageFingerprint([string]$Root) {
    Get-ChildItem -LiteralPath $Root -File -Recurse -Force | ForEach-Object {
        $relative = $_.FullName.Substring($Root.Length + 1).Replace('\', '/')
        '{0} {1}' -f $relative, (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
    } | Sort-Object
}
$expected = @(Get-PackageFingerprint $source)
$actual = @(Get-PackageFingerprint $target)
if ($expected.Count -eq 0 -or $actual.Count -eq 0) { throw '技能目录为空' }
if (Compare-Object $expected $actual -CaseSensitive) { throw '安装文件与源码不一致' }
'PASS: 安装文件集合与 SHA-256 一致'
```

macOS / Linux 可用 `diff` 比较完整目录；相同才会输出 PASS，存在差异或读取失败时返回非零状态：

```sh
diff -r ./skills/codex-subagent-routing "$HOME/.agents/skills/codex-subagent-routing" &&
  printf '%s\n' 'PASS: 安装文件集合与内容一致'
```

### 结构与规则

如果本机的 `skill-creator` 带有 `scripts/quick_validate.py`，可运行其结构校验器。下面示例需要 Python 与 PyYAML；校验器位置以本机技能目录为准，缺少校验器时记录为未运行。

```powershell
$ErrorActionPreference = 'Stop'
$codexConfigRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$validator = Join-Path $codexConfigRoot 'skills/.system/skill-creator/scripts/quick_validate.py'
if (-not (Test-Path -LiteralPath $validator -PathType Leaf)) { throw '未找到结构校验器，请核对 skill-creator 的安装位置' }
python -X utf8 -B $validator './skills/codex-subagent-routing'
if ($LASTEXITCODE -ne 0) { throw '技能结构校验失败' }
```

结构校验只检查元数据、命名和未完成占位符。规则审阅需逐项检查下面的边界样例，尤其是直接父代理上限、Luna/max、禁止的强度组合、角色配置覆盖、完整历史继承和未知模型处理。正文或参考资料变化后，应重新核对样例与引用；公开测评按日期和来源解释。

### 会话加载与效果

在新会话中明确调用 `$codex-subagent-routing`，要求只读取技能并解释入口规则与模型上限，不启动子代理。核对技能列表、实际文件读取记录和生效的 `AGENTS.md`；回答中出现技能名称本身不足以确认加载。

文件一致、结构通过、规则审阅、会话加载和真实任务效果是不同证据。模型身份需要宿主运行记录；成本与成功率需要代表性任务的验收和用量数据。本仓库未提供本地成本节省或效果相等的实测结论，也不会自动发起付费模型试验。

随发布保留简短的验证说明即可：日期、版本或文件哈希、检查命令、通过项与未运行项。原始会话日志和私人任务材料无需随仓库分发。

## 提炼的经验

这些来源用于比较设计，以下规则以本技能自己的约束为准，没有复制上游的整套流程或采纳其性能宣传。

| 参考 | 吸收的部分 | 保留的区别 |
| --- | --- | --- |
| [Superpowers：模型选择](https://github.com/obra/superpowers/blob/5bf4e78011075bcfc0dc295f0724994cd123ee71/skills/subagent-driven-development/SKILL.md#model-selection) | 考虑交接与重试成本；评审按实际需要选档 | 不采用泛化难度阶梯或文件数硬分档，不固定在某轮升级，也不要求终审总用最高模型 |
| [OMX：模型参数与来源](https://github.com/Yeachan-Heo/oh-my-codex/blob/cdc24a71408ebd6bd0362f52170f0d7998f77007/src/team/model-contract.ts) | 区分请求值、继承值、默认值与最终参数 | 参数解析与实际运行身份分别说明，不搬入团队运行时 |
| [DSH Agent Teams：模型选择](https://github.com/NanmiCoder/dsh-agent-teams/blob/87c95c94d7847e4a242cb589916adc519981175f/src/members.ts#L274) | 换模型后重新核对推理强度；使用前解析最终配置 | 采用本技能的显式强度表，Luna 始终为 `max`；不复制恢复调度器 |
| [OpenAI Docs：子代理模型与推理强度](https://learn.chatgpt.com/docs/agent-configuration/subagents) | 显式设置模型与强度；区分默认、继承和角色配置 | 本技能的子代理范围是个人策略，不将主代理 Ultra 继承给子代理 |
| [公开能力测评参考](skills/codex-subagent-routing/references/benchmark-evidence.md) | 分别比较软件修改、仓库理解、终端任务、科学代码、事实可靠性和长上下文 | 区分 AA 模型框架、Codex 框架及 OpenAI 报告；不拿综合分替代具体能力或本地一次完成率 |

## 边界样例

下面是规则审阅用例，不是模型性能测试结果。

| 情境 | 预期路由判断 |
| --- | --- |
| Sol 父代理；大量独立、同规则的字段修正，有明确检查 | 考虑 Luna / `max`；所需能力是合同应用，数量本身不支持换模型 |
| Sol 父代理；有最小复现和函数范围，验收能覆盖相关输入，需定位参数处理错误 | 比较 Luna / `max` 与 Sol / `medium`；验收充分时优先较低总成本候选 |
| Astra/ultra 主代理；实现前需理解两个函数的隐含返回约定，有直接回归检查 | 考虑 Sol / `medium`；理由是局部语义重建，不从主代理继承 Ultra |
| Sol/ultra 主代理；只读追踪多个回调和状态所有权，需解释异常发生条件 | 比较 Sol / `high`、`xhigh`；所需能力是跨路径语义追踪，只读不等于简单提取 |
| Astra 父代理；两个模块按已定接口实现，有集成检查 | 考虑 Luna / `max`；横文件和“集成”名称不决定模型 |
| Sol 父代理；检查一处修改是否符合已定合同并补漏测试 | 考虑 Luna / `max`；核验隐含安全语义则重新比较相关能力，评审角色本身不定档 |
| Astra 主代理；反复编译和终端探测后需根据反馈修正故障假设 | 比较 Sol / `xhigh`、`max` 与允许的 Astra 候选；采用终端能力和返工成本证据，不只看综合分 |
| Astra 主代理；实现已给定伪代码的数值算法，输入假设、误差容限与参考结果齐全 | 比较 Luna/max 与 Sol/medium，保留 Luna；“科学代码”本身不支持升档 |
| Sol 主代理；算法已知，但需分析浮点累积误差和既有代码的边界语义，参考测试覆盖不足 | 比较 Sol/medium、high；理由是具体数值与集成语义缺口，不直接跳到 xhigh/max |
| Astra 主代理；需推导新的递推关系并验证不变量、复杂度或误差界 | 明确推导缺口后比较允许的候选；持续推导可考虑 Sol/xhigh、max 与 Astra，但不预设后者更优，映射标为推断 |
| Sol 主代理；只需用已知公式作两步推导，并可独立核对结果 | 保留 Luna/max 或 Sol/medium 为候选；出现“推导”不构成强度下限 |
| Astra 主代理；需要可靠综合多个冲突来源，证据已取回 | 比较 Sol 与 Astra/medium 或 high 的事实可靠性；公开分数是参考，来源覆盖仍需验收 |
| Astra 主代理；长文中按明确字段提取带位置的证据，有对照检查 | 比较 Luna/max 与 Sol/medium；AA-LCR 支持考虑 Luna，长度本身不支持 Astra |
| Sol/ultra 主代理；需搜索反例并维护多个状态路径，普通推理遗漏关键分支 | 可直接考虑 Sol / `max`；根据具体探索缺口选强度，无需逐档试错 |
| Astra 主代理；要求设计并发恢复机制，无同类本地效果证据 | 识别状态推理与因果需求后比较候选，说明映射是推断；“架构/并发”不能直接推出 Astra |
| 任务预算相近，但相关能力一方较强，综合分另一方更高 | 优先相关能力与验收证据；小分差或跨框架结果不能证明稳定优势 |
| Sol 已掌握完整修复上下文，只差少量关联调整与最终验证 | 保留上下文的总成本可能更低；不为换用 Luna 制造交接 |
| 近期 Sol 调用远多于 Luna | 不据此改变下一次路由，也不将比例纳入优化观察指标 |
| 只说“把整个系统做好”，没有子任务边界 | 返回调用方补充目标与验收，不用 Sol 代替缺失的任务定义 |
| Sol 父代理；用户要求 Astra 子代理 | 报告上限冲突，不启动，也不静默替换 |
| Astra 主代理派出的 Sol 子代理想继续派 Astra | 拒绝；嵌套调用依据直接父代理上限，不借用根代理的 Astra 资格 |
| Astra/ultra 主代理；角色将子代理固定为 Astra/max 或 Sol/ultra | 拒绝不合规的有效组合，不以宿主支持为由越过个人范围 |
| Luna 父代理；角色配置固定为 Sol | 拒绝不合规有效配置，不能只靠显式 Luna 参数宣称符合上限 |
| Luna 父代理；宿主不支持 Luna / `max` | 报告不可用，保留在调用方，不改用 Sol 或其他 Luna 强度 |
| 失败来自认证或网络 | 处理或报告实际阻塞，不据此升档 |
| Luna 第一次测试失败，错误定位到一个明确的参数名 | Luna 定向修正；单次失败不自动升档 |
| Astra 父代理；用户明确选择 Sol/high 处理简单任务 | Sol / `high`；说明用户选择，不编造能力或性价比优势 |
| 要求 Luna 路由，却使用会继承父设置的完整历史 fork | 改用宿主支持的可显式路由模式；不能将继承路径报告为 Luna 路由 |
| 宿主全局子代理默认是 Luna，但本次任务适合 Sol/medium | 显式指定 Sol / `medium` 并核对有效参数；默认值不代替任务判断 |

## 维护

本仓库是该技能的编辑源。本机 `agent-config` 中的同名包是分发快照，其 manifest 的 `authoring_source` 指向这里；同步工具仍只从快照复制到已安装目录，不会自动读取本仓库。

修改安装包后，刷新 `agent-config` 对应包的完整内容、内容哈希目录名与 manifest，再仅同步该技能。检查三处完整目录的字节一致，避免旧快照覆盖新版本。安装包包含 `SKILL.md`、`references/benchmark-evidence.md` 与 `LICENSE`。这是维护者的分发方式，普通使用者按上面的复制步骤安装即可。

`README.md` 为英文主文档，`README.zh-CN.md` 为中文副文档。修改说明时保持两份内容一致；两份 README 均不进入安装包。

校验应分别覆盖技能结构、路由约束和分发一致性。文件更新不证明新会话已经加载，也不证明实际模型身份、成本节省或效果相等。

## 许可证

本仓库原创内容使用 [MIT License](LICENSE)。技能目录中的 `LICENSE` 是根许可证的普通文件副本，修改许可证时一并刷新，供单独复制或分发技能时保留。外部参考资料仍适用各自的许可与使用条款。
