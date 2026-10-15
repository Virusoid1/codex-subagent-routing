# Subagent Routing

[English](README.md) | 简体中文

一个支持 **Codex 与 Claude Code** 的通用路由技能：为已经授权的子任务选择现有子代理角色、相关任务技能、模型与推理强度，并在请求优化时根据评估证据修订路由规则。项目提供技能指令与预设，不提供派发服务或后台优化器。

技能入口为 [SKILL.md](skills/codex-subagent-routing/SKILL.md)。安装名暂时保留 `codex-subagent-routing`，兼容已有引用。通用指令与[宿主规则](skills/codex-subagent-routing/references/host-contracts.md)、[模型策略](skills/codex-subagent-routing/references/profiles.md)、[评估流程](skills/codex-subagent-routing/references/evaluation.md)分开维护。比较验收质量、一次完成率、时延和包含失败尝试与父代理返工的总完成成本。调用占比可用于描述分布，但不作为优化目标。

## 路由、复用、评估与改进

| 能力 | 已包含的内容 |
| --- | --- |
| 复用预定义代理与技能 | 检查可用角色与相关已安装技能，同时考虑模型绑定、工具可用性和技能加载；可选的原生角色模板位于 `assets/agents/`。 |
| 选择优化目标 | `quality`（高质量）、`balanced`（平衡）、`efficiency`（节省，内置默认）；调用 Skill 时可显式指定，在相同验收要求和允许模型池内调整取舍。 |
| 配置其他模型池 | 用小型 TOML 策略文件描述模型与推理强度、直接父代理允许调用的范围；策略文件与宿主原生代理定义分开。 |
| 评估并修订规则 | 关联用量、验收、失败、修正与完整成本；保留基线，形成局部候选改动，再用保留证据检查。 |

普通路由不会自动改写技能。明确请求改进时，代理可以分析证据并修改获准的源文件。只有用量时只能说明分布，不能证明路由改善。附带的[结果记录模板](skills/codex-subagent-routing/assets/task-outcome.example.json)用于补充任务级证据，不是已经测得或会自动填充的数据。

多日评估须区分策略生效时段，并将主代理用量与路由改动能影响的子任务分开。外部账单在时间窗口和覆盖范围核对一致前单独保留；平均单次费用不能用于给替代路由定价。评估流程先明确这些边界，再调整模型偏好。

路由包含以下四项判断与记录：

- 新工作包开始前核对当前安装的策略，派发前核对实际模型、强度、角色与 fork 设置。规则变化时重新读取；记忆中的路由和已有代理不能替代当前模型池。同一任务内复用未变化的参考内容。
- 每次向已有代理交付新工作包前，重新比较模型。继续或修复同一验收任务不必新建代理；相关上下文的保留收益足以支持原路由时可以继续复用。
- Codex 个人模型池选择 Sol 时，简短说明本任务合理预期的可靠性、返工、时延或上下文收益。可以初次直接选 Sol，不要求 Luna 先失败，也不必证明能力缺口。检查能发现错误，修复仍可能很贵；未测得的收益标为判断。
- 在已有任务报告或本地结果记录中保留派发理由、首次交付判断、最终验收、返工和可归属用量。缺失证据保持未知；只读采集器不会生成这些判断或自动填充模板。

验收与任务风险相称：区分必需检查和可选改进，必需检查通过后即停止。不因为执行者是 Luna 就增加更严门槛，也不为可选措辞、风格或假设性的边缘情况反复要求返工。明确要求和具体正确性风险仍需满足。可选润色不抹去首次验收成功，必需修复则计入返工。修复停滞时，由调用方诊断缺口，不重复发送同样的要求。

[派发检查](skills/codex-subagent-routing/references/host-contracts.md#codex-dispatch-checks)区分请求参数不合规、宿主实际设置不符和能力不足。更新文件不会刷新运行中会话的已加载指令，也不会改变已有子代理的模型；须核对下一次实际读取和派发。当前模型池之外的代理不再接收新指派，但不因规则文件更新就取消已经运行的工作。整个项目只用 Luna 不自动构成错误，也不能证明省钱；仍按工作包需求和验收结果比较。

Codex 已有个人模型预设与本地用量读取器。Claude Code 已有宿主适配说明与原生角色模板，需要按实际供应商配置模型池；当前统计脚本尚不读取 Claude 日志。两端适配均未在本轮进行付费模型试验。

## 内置 Codex 个人预设

以下限制来自 [codex-personal.toml](skills/codex-subagent-routing/profiles/codex-personal.toml)，作为 Codex 的兼容默认值。**Sol 指 GPT-6.1 Sol（`gpt-6.1-sol`）；Luna 和 Astra 仍为 GPT-6。** 这些限制不是跨供应商的通用等级。[能力比较](skills/codex-subagent-routing/references/codex-capabilities.md)采用 [2026-09-30 核对的测评证据](skills/codex-subagent-routing/references/benchmark-evidence.md)，区分当前 GPT-6.1 Sol 的实测、历史 GPT-6 Sol 数据与任务适配推断。

| 主代理示例 | 允许的子代理组合 |
| --- | --- |
| Astra / `ultra` | Luna / `max`；Sol / `high`、`xhigh`、`max`；Astra / `medium`、`high`、`xhigh` |
| Sol / `ultra` | Luna / `max`；Sol / `high`、`xhigh`、`max` |

Sol 子代理使用 `high`、`xhigh` 或 `max`；即使宿主支持，`medium` 也不在当前策略范围内。子代理不使用 `ultra`，Astra 子代理不使用 `max`。嵌套调用仍受直接父代理的模型上限约束：Astra 主代理派出的 Sol 也不能再派 Astra。其他主代理强度下仍使用同样的子代理范围，不修改主代理设置。

路由先识别决定任务成败的能力：按已知合同实现、理解仓库隐含语义、根据终端反馈诊断、科学与算法推理、事实可靠性，或长文本提取与综合。再比较相关候选的能力证据、推理强度收益、验收覆盖和实际成本。文件数量、只读、评审、架构等标签都不直接指定模型。

科学代码进一步区分两种工作：**已知算法实现**，按给定方法、假设和验收条件比较 Luna/max 与 Sol/high、xhigh；**需要推导算法**，先明确尚缺的递推关系、不变量、正确性论证、误差界或复杂度界，再按所需推理能力比较允许的模型与强度。推导不自动指定高档模型；运行几个测试也不能代替对算法假设与论证的检查。

新测评不支持“强度越高，效果必然越好”。2026-09-30 核对的 Artificial Analysis Codex 框架结果如下，版本为 Coding Agent Index v1.5：

| Sol 强度 | 编码代理指数 | 每个编码任务 API 成本（美元） |
| --- | ---: | ---: |
| medium | 61 | 0.70 |
| high | 60 | 0.89 |
| xhigh | 63 | 1.04 |
| max | 60 | 1.55 |

来源：[AA Codex 测评](https://artificialanalysis.ai/agents/coding-agents/comparisons/claude-code-vs-codex)。medium 行保留为当前子代理策略范围外的有日期证据，不授权该路由，也不能证明 high 更优。仓库理解与终端工作比较 high 和 xhigh 时，使用各自的实测与具体任务需求；有具体推理需求支持时也可选择 max，但不自动升档。这些是经四舍五入的测评点估计，不是本地一次完成率或订阅费用。模型级 Intelligence Index 的排序与任务组合不同，两套测评分别使用。

算法推导应围绕尚缺的论证或知识，比较准确模型版本的证据。[SciCode 因可能存在数据集错误而处于审查中](https://artificialanalysis.ai/evaluations/scicode)，不凭它的小分差决定路由；SciCode 和 HLE 也未直接区分实现与推导。Luna/max 仍适合纳入已知、可核验方法与来源提取的候选；低 token 单价不意味着每项任务都更快。

优先采用相同工作流的代表性验收证据，公开测评作为有日期、有模型强度和运行框架说明的参考。未测过的能力映射必须标为推断；不编造成功概率、综合权重或自动升档阈值。参考资料按需加载和复用，不为每次派发重复联网查询，不自动发起付费试验。

## 安装

需要支持本地技能的宿主。实际派发还要求宿主提供子代理工具，并能确定选中的有效模型与强度组合；无法确定调用方模型或有效参数时，技能会保留任务在调用方。无需 MCP、插件运行时或常驻服务。

从本仓库根目录运行下面一种安装方式，完整复制 `skills/codex-subagent-routing`，包括 `SKILL.md`、`references/`、`profiles/`、`assets/` 和 `LICENSE`。Codex 示例使用个人目录 `~/.agents/skills`，项目级可使用 `.agents/skills`，参见 [OpenAI Docs：技能位置](https://learn.chatgpt.com/docs/build-skills)。

Claude Code 使用相同复制步骤，把目标根目录改为 `~/.claude/skills` 或项目的 `.claude/skills`，参见 [Claude Code：技能](https://code.claude.com/docs/en/skills)。调用时选择已配置的 Claude 策略。复制技能包不会把可选角色模板自动安装到任一宿主的 agents 目录。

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

目标共三档：

| 目标 | 取舍方式 |
| --- | --- |
| `quality` | 高质量：在预算和时延限制内优先首次交付可靠性与相关质量，不自动选择最高模型或强度。 |
| `balanced` | 平衡：满足验收和时延要求，平衡质量与总完成成本。 |
| `efficiency` | 节省：在满足同等必需检查的候选中，优先总完成成本更低的方案，包含尝试、父代理修正、上下文传递、工具循环和审阅成本。内置默认档位。 |

使用内置策略时，`$codex-subagent-routing 任务描述` 默认采用 `efficiency`。

Codex：`$codex-subagent-routing quality 使用 codex-personal 策略，为这个已经授权的子任务复用合适角色和相关技能。`

Claude Code：`/codex-subagent-routing efficiency 使用 <policy-path> 中已配置的策略，为这个已授权子任务选择路由。` 将路径替换为实际文件；无法确定模型池时报告问题，不自行猜测。

在技能名后直接写 `quality`、`balanced` 或 `efficiency`，再接任务描述即可。`objective=quality` 等命名写法和等价的明确自然语言要求仍然有效；任务其他位置偶然出现这些词不视为选择目标。显式选择只覆盖本次调用；省略时采用所选策略的 `default_objective`。这是提示中的写法，不是新增的宿主 CLI 参数，也不会持久修改配置。未知或冲突的显式目标需要澄清，不静默回退。三档都不改变验收要求、允许模型池和直接父代理上限。

评估：`使用路由技能，审阅 eval/reports 中的用量和任务结果记录，在可比较任务内分析一次通过率、返工和总完成成本。报告证据缺口与局部候选改动，暂不应用。`

改进：`根据这些 evaluation 结果改进本仓库的路由策略。保留基线和用户限制，应用有证据支持的改动，把规则检查与真实任务效果分开报告。`

路由结果包含宿主、策略、目标、角色、相关技能、模型与强度、所需能力、理由和验收检查。调用方负责派发与执行；队列、等待、取消、工作区与代理生命周期仍不属于本技能。

Claude Code 的项目 `CLAUDE.md` 可加入等价规则：`For already-authorized subagent work, use the codex-subagent-routing skill with the project's configured Claude policy. This instruction does not authorize delegation.` 保留其他规则，并在新会话核对加载。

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

下面是内置 Codex 预设的规则审阅用例，不是模型性能测试结果。其他模型池按所选策略的明确允许范围与对应宿主合同判断。

| 情境 | 预期路由判断 |
| --- | --- |
| Sol 父代理；大量独立、同规则的字段修正，有明确检查 | 考虑 Luna / `max`；所需能力是合同应用，数量本身不支持换模型 |
| Sol 父代理；有最小复现和函数范围，验收能覆盖相关输入，需定位参数处理错误 | 比较 Luna / `max` 与 Sol / `high`；验收充分时优先较低总成本候选 |
| Astra/ultra 主代理；实现前需理解两个函数的隐含返回约定，有直接回归检查 | 考虑 Sol / `high`；理由是局部语义重建，不从主代理继承 Ultra |
| Sol/ultra 主代理；只读追踪多个回调和状态所有权，需解释异常发生条件 | 比较 Sol / `high`、`xhigh`；所需能力是跨路径语义追踪，只读不等于简单提取 |
| Astra 父代理；两个模块按已定接口实现，有集成检查 | 考虑 Luna / `max`；横文件和“集成”名称不决定模型 |
| Sol 父代理；检查一处修改是否符合已定合同并补漏测试 | 考虑 Luna / `max`；核验隐含安全语义则重新比较相关能力，评审角色本身不定档 |
| Astra 主代理；反复编译和终端探测后需根据反馈修正故障假设 | 比较 Sol / `high`、`xhigh`；具体任务证据支持时保留允许的 Astra 候选，区分测试框架并考虑返工成本 |
| Astra 主代理；实现已给定伪代码的数值算法，输入假设、误差容限与参考结果齐全 | 比较 Luna/max 与 Sol/high、xhigh，保留 Luna；“科学代码”本身不支持升档 |
| Sol 主代理；算法已知，但需分析浮点累积误差和既有代码的边界语义，参考测试覆盖不足 | 比较 Sol/high、xhigh；理由是具体数值与集成语义缺口，强度更高本身不能证明收益 |
| Astra 主代理；需推导新的递推关系并验证不变量、复杂度或误差界 | 明确推导缺口后比较允许的候选；持续推导可考虑 Sol/high、xhigh、max 与 Astra，但不预设后者更优，映射标为推断 |
| Sol 主代理；只需用已知公式作两步推导，并可独立核对结果 | 保留 Luna/max 或 Sol/high 为候选；出现“推导”不构成强度下限 |
| Astra 主代理；需要可靠综合多个冲突来源，证据已取回 | 比较 Sol 与 Astra/medium 或 high 的事实可靠性；公开分数是参考，来源覆盖仍需验收 |
| Astra 主代理；长文中按明确字段提取带位置的证据，有对照检查 | 比较 Luna/max 与 Sol/high、xhigh；AA-LCR 支持考虑 Luna，长度本身不支持 Astra |
| Sol/ultra 主代理；需搜索反例并维护多个状态路径，普通推理遗漏关键分支 | 可直接考虑 Sol / `xhigh` 或 `max`；根据具体探索缺口选强度，无需逐档试错 |
| Astra 主代理；要求设计并发恢复机制，无同类本地效果证据 | 识别状态推理与因果需求后比较候选，说明映射是推断；“架构/并发”不能直接推出 Astra |
| 任务预算相近，但相关能力一方较强，综合分另一方更高 | 优先相关能力与验收证据；小分差或跨框架结果不能证明稳定优势 |
| Sol 已掌握完整修复上下文，只差少量关联调整与最终验证 | 保留上下文的总成本可能更低；不为换用 Luna 制造交接 |
| 已有 Sol 代理完成诊断，接下来要接收可独立验收的文档或指定测试任务 | 视为新工作包，重新比较允许的候选；即使继续复用代理，也使用新任务 ID |
| 仅以任务“复杂”为由选择 Sol，没有针对该任务的预期收益 | 简短说明相关任务特征和预期收益，有理由的推断即可；不虚构 Luna 缺陷，也不强制配额 |
| 检查能覆盖可能的错误，但关联约束使修复与父代理复核代价较高，尚无同类本地结果 | 可根据预期减少返工初次直接选 Sol；标明这是推断，不要求先试 Luna |
| Sol 继续处理原验收合同下尚未解决的假设与修复 | 保留同一任务记录及首次交付判断，记录后续修复；跟进次数本身不代表返工 |
| 代理自报成功，但没有父代理验收证据或可归属用量 | 验收和完成用量保持未知，不计为已验收成果 |
| Luna 已满足必需检查，但评审者偏好另一种措辞或范围外完善 | 验收交付并列出可选建议；不单凭这种偏好要求返工或否定首次验收成功 |
| 必需回归检查仍失败，重复修复请求没有进展 | 将具体缺口交回调用方诊断或重新分配，不无限重试，也不把失败记为通过 |
| 近期 Sol 调用远多于 Luna | 不据此改变下一次路由，也不将比例纳入优化观察指标 |
| 只说“把整个系统做好”，没有子任务边界 | 返回调用方补充目标与验收，不用 Sol 代替缺失的任务定义 |
| Sol 父代理；用户要求 Astra 子代理 | 报告上限冲突，不启动，也不静默替换 |
| Astra 主代理派出的 Sol 子代理想继续派 Astra | 拒绝；嵌套调用依据直接父代理上限，不借用根代理的 Astra 资格 |
| Astra/ultra 主代理；角色将子代理固定为 Astra/max 或 Sol/ultra | 拒绝不合规的有效组合，不以宿主支持为由越过个人范围 |
| 用户或角色要求 Sol/medium，宿主支持该组合 | 报告与当前策略的冲突，不派发，也不静默替换为其他强度 |
| Luna 父代理；角色配置固定为 Sol | 拒绝不合规有效配置，不能只靠显式 Luna 参数宣称符合上限 |
| Luna 父代理；宿主不支持 Luna / `max` | 报告不可用，保留在调用方，不改用 Sol 或其他 Luna 强度 |
| 失败来自认证或网络 | 处理或报告实际阻塞，不据此升档 |
| Luna 第一次测试失败，错误定位到一个明确的参数名 | Luna 定向修正；单次失败不自动升档 |
| Luna 首次实质性失败已暴露推理能力不匹配，或需要父代理重做大量分析 | 派发方可在直接父代理上限内立即改选 Sol；不要求额外重试 Luna 或累计固定失败次数 |
| Astra 父代理；用户明确选择 Sol/high 处理简单任务 | Sol / `high`；说明用户选择，不编造能力或性价比优势 |
| 要求 Luna 路由，却使用会继承父设置的完整历史 fork | 改用宿主支持的可显式路由模式；不能将继承路径报告为 Luna 路由 |
| 宿主全局子代理默认是 Luna，但本次任务适合 Sol/high | 显式指定 Sol / `high` 并核对有效参数；默认值不代替任务判断 |
| 恢复的会话仍记得 GPT-6 Sol，但当前策略只包含 GPT-6.1 Sol | 重读当前技能与策略，重新比较允许的候选；不派发已移除的 ID，也不把旧用量改标为 Sol 6.1 |
| 仅覆盖 Luna 模型后得到 high，或父代理使用 ultra | 使用宿主支持的显式 max 与兼容的 fork/角色；派发前确认最终组合符合选定路由 |
| 旧代理掌握有用上下文，但其组合不在更新后的模型池 | 保留既有证据；继续指派前使用支持的合规重派或由调用方处理；普通跟进消息不改变模型 |
| 一个项目全用 Luna，另一个项目更多用 Sol，但缺少可比验收记录 | 区分任务组合和策略版本；不从用量占比推断返工、节省或最优比例 |

## 本地用量评估

独立的[本地评估工具](eval/README.zh-CN.md)通过 Codex 本地线程图和逐次响应记录，区分子代理与主代理用量。支持日期范围、模型与推理强度及每日汇总、代理子树筛选、压缩开销、可选价格估算，以及带完整性诊断的 CSV/JSON 导出。

```sh
python eval/subagent_usage.py --timezone +08:00
python eval/subagent_usage.py --timezone +08:00 --format html --output eval/reports/agents.html
```

离线 HTML 报告通过共用纵轴的两根并排堆叠柱，对比主代理与子代理。可切换响应次数、token 用量，并展示或合并同一模型的不同推理强度。HTML 默认包含两类代理；所有格式都可以用 `--scope root` 单独查看主代理。

需要 Python 3.10+，运行时只依赖标准库，不联网、不调用模型。评估工具属于仓库工具，不包含在安装技能中。计数描述观测到的用量，不衡量验收质量，也不设定模型调用配额。验证命令和证据边界见工具说明。

## 维护

本仓库是该技能的编辑源。本机 `agent-config` 中的同名包是分发快照，其 manifest 的 `authoring_source` 指向这里；同步工具仍只从快照复制到已安装目录，不会自动读取本仓库。

修改安装包后，按当前 manifest 版本刷新 `agent-config` 对应包和已安装副本；旧内容哈希结构还需要更新目录名及 manifest 引用。仅同步该技能，保留其他正在进行的配置修改，不附带触发整个配置仓库迁移。检查三处完整目录的字节一致，避免旧快照覆盖新版本。安装包包含 `SKILL.md`、`references/`、`profiles/`、`assets/` 与 `LICENSE`。这是维护者的分发方式，普通使用者按上面的复制步骤安装即可。

`README.md` 为英文主文档，`README.zh-CN.md` 为中文副文档。修改说明时保持两份内容一致；两份 README 均不进入安装包。

校验应分别覆盖技能结构、路由约束和分发一致性。文件更新不证明新会话已经加载，也不证明实际模型身份、成本节省或效果相等。

## 许可证

本仓库原创内容使用 [MIT License](LICENSE)。技能目录中的 `LICENSE` 是根许可证的普通文件副本，修改许可证时一并刷新，供单独复制或分发技能时保留。外部参考资料仍适用各自的许可与使用条款。
