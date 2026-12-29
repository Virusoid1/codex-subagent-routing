# 子代理路由

[English](README.md) | 简体中文

这是面向 Codex 或 Claude Code 原生工作流的轻量子代理选择指南，并提供可选的只读采集器，用于查看已记录的 Codex 用量。

如果你希望由宿主管理子代理，同时明确路由选择并查看用量记录，这个 Skill 会指导角色、任务技能、模型和推理档位的选择。目标是在质量、耗时和总完成成本之间做合理取舍，成本包括重试和父代理返工。

**项目亮点**

- **按任务选模型：** `quality`、`balanced`、`efficiency` 三档指导模型与推理档位选择，主代理（包括 Ultra）保持不变。
- **默认轻量：** 基于 Markdown，无需额外路由服务；精简安装即可使用，全量包按需补充评估和配置资源。
- **策略与角色可定制：** 分别管理模型/档位限制和原生角色指令，不会自动启用自定义配置。
- **只读本地证据：** 离线分析 Codex 用量；任务结果需另行评估，结合验收、返工和总成本判断路由，而非追求模型调用占比。

[默认路由策略](#默认路由策略) | [项目包含什么](#项目包含什么) | [自动路由](#通过-agentsmd-自动使用路由) | [快速开始](#快速开始) | [选择目标](#选择目标) | [自定义路由](#自定义路由) | [文档导航](#文档导航)

## 默认路由策略

Codex 采用内置策略时默认使用 `efficiency`。三档共用相同的模型池、权限和验收标准。

- **执行已知规则。** 可以完整比对的机械变更选 Luna `max`。有明确预期和有效测试的实现选 Terra `high`。交互条件较多时选 Terra `xhigh`，完整推导已知不变量可用 `max`。
- **需要判断。** 能用一次便宜的检查定位问题、修错只影响局部时，节省档选 Terra `high`，平衡档选 Astra 6.3 `medium`，质量档选 Astra 6.3 `high`。错误会在验证前扩散时，三档直接选 Astra `high`。只有多个高代价决策必须一起推演才能验证时才用 `xhigh`。
- **特殊情况。** 解释隐含的仓库行为可考虑 Sol 6.1 `max`。当上限或宿主排除 Astra，或有任务表现、计费优势的依据时，再比较 Sol 6.2。[三档任务选择表](skills/codex-subagent-routing/references/profiles.md#personal-effort-choices)
- **主代理保持不变，包括 Ultra。** 子代理遵守直接父代理的模型上限，不使用 Ultra。
- **精简版与全量版使用相同的路由策略。** 全量版增加评估和自定义资源，不改变默认行为。

具体规则见[目标档位](#选择目标)和[允许的模型与推理档位](#内置模型策略)。显式选择的自定义策略会替换这些默认值；Claude Code 需要另行明确配置模型池。

[2026-12-12 的 Codex 评测和额度说明](skills/codex-subagent-routing/references/benchmark-evidence.md#astra-and-sol-evidence-checked-2026-12-12)与[Terra 资料](skills/codex-subagent-routing/references/benchmark-evidence.md#terra-evidence-checked-2026-10-27)仅作为选择依据。适用套餐在标准速度下的额度优势不能用于推算额外购买的 credits 或 API 支出。实际验收率、耗时和节省幅度仍需本地任务验证。

## 项目包含什么

| 组成 | 用途 |
| --- | --- |
| **路由 Skill** | 在派发前，指导主代理选择子代理角色、任务技能、模型和推理档位。 |
| **路由策略** | 规定允许的子代理模型、推理档位和直接父代理上限。它与原生角色文件分开；角色文件描述子代理的职责和指令。 |
| **用量采集器** | 完整安装包含只读的 Codex 用量元数据采集器；它不评估任务结果，也不读取 Claude Code 日志。 |

这是一个基于 Markdown 的技能，**不是模型代理服务，也不是代理运行时**。子代理仍由 Codex 或 Claude Code 启动和管理。Skill 不会替你切换主模型、授予权限，也不保证降低成本；实际质量和节省效果需要结合任务证据判断。

## 通过 AGENTS.md 自动使用路由

**在 Codex 中日常使用：** 按[安装指南](README_Agents.md)安装技能，再把下面的简短规则加入项目的 `AGENTS.md`；若希望跨项目使用，则加入 Codex home 下的 `AGENTS.md`。之后正常描述任务即可，不必每次都提到技能名。

```markdown
## Subagent routing

Before authorized delegation, read and follow `codex-subagent-routing`, using
the user's objective or profile default. Keep the main agent unchanged,
including Ultra; if compliant routing cannot be verified, keep work with the caller.
```

这条规则要求 Codex 在已授权的派发前读取技能。添加后开启新会话。文件路径引用和加载检查的详细步骤见 [Agent 安装指南](README_Agents.md#optional-agentsmd-integration)。

**Ultra 留给主代理。** 子代理按所选目标和[允许的模型与档位](#内置模型策略)运行，不继承 Ultra。Ultra 不会自动选择 `quality` 或开启派发权限。其他主代理档位同样适用，这不是界面模式切换功能。

现有子代理与新子代理按任务适配、上下文相关性和剩余完成成本进行比较，不默认优先复用或新建。[复用与交接检查](skills/codex-subagent-routing/SKILL.md#dispatch-and-handoff)涵盖忙碌的子代理、过时假设和独立审查。

## 快速开始

### 选择安装模式

| 模式 | 包含内容 | 适用场景 |
| --- | --- | --- |
| **Minimal（默认）** | 路由入口、许可证、默认策略、策略与宿主约定、扩展索引。路由运行时不需要 Python。 | 日常子代理路由。 |
| **Full** | Minimal 的全部内容，以及能力比较、评估、自定义、配置和宿主支持指南；策略与原生角色模板；一份结果记录模板；放在 `scripts/evaluation/` 下的 6 个独立评估文件。 | 本地 Codex 用量分析或需要额外配置材料。 |

Codex 和 Claude Code 使用同一技能包，但应选择各自已确认的技能目录。Full 模式的评估需要 Python 3.10 以上版本，且只读取 Codex 日志。Minimal 模式仍可在技能包外创建或自定义用户策略和原生角色；Full 模式额外提供示例与指南。安装模板不会激活它们。

### 1. 预览安装

在可信的仓库检出目录中，向 Coding Agent 提出以下任一请求：

```text
阅读 README_Agents.md，并预览为当前宿主个人范围安装 Minimal 模式。不要写入文件。
```

如果需要完整包，请改为：

```text
阅读 README_Agents.md，并预览为当前宿主个人范围安装 Full 模式。不要写入文件。
```

可选的策略或角色配置请求：

```text
使用 Full 技能中的配置指南，帮助我起草未激活的策略或角色。
询问缺少的宿主/模型池、默认目标、任务偏好、角色用途和新草稿目录。
先预览；只有我明确要求后才写入，不要激活草稿。
```

安装器默认只预览，不写入文件。核对目标路径、模式、文件清单和指纹后，在原请求已授权该确切路径和模式时使用该指纹应用。安装器只创建不存在的目标目录。命令、收据和升级方法见 [Agent 安装指南](README_Agents.md)。安装不会激活角色或策略、修改指令或权限，也不证明运行时已加载；路由前请确认宿主支持。

使用 ChatGPT 登录 Codex CLI 时，GPT-6.3 Astra 需要 **0.177.1 或以上**。参见[宿主兼容性和来源](README_Agents.md#check-host-compatibility)。

### 2. 按需显式调用

希望直接指定？在任务前写上技能名和目标即可，无论是否添加了可选的 `AGENTS.md` 规则，都能使用这种方式。

在 Codex 中：

```text
$codex-subagent-routing balanced 按验收标准审查这次改动。
```

在 Claude Code 中，还需指定与实际供应商匹配的策略：

```text
/codex-subagent-routing balanced 使用 <policy-path> 中的策略审查这次已授权的改动。
```

路由 Skill 本身不需要 API 密钥、Python、Node.js 或后台服务。实际执行使用宿主的访问权限、工具和计费方式。

## 选择目标

| 目标 | 选择依据 | 需连续排查、每一步都能局部验证时 |
| --- | --- | --- |
| `quality` 质量 | 优先提高首次交付可靠性，较早用 `high` 处理不确定判断 | Astra `high` |
| `balanced` 平衡 | 兼顾可靠性、验收耗时和成本，一次判断可用 `medium` | Astra `high` |
| `efficiency` 节省（内置默认） | 优先降低含检查和返工的总成本 | Astra `medium` |

在 `efficiency` 下，如果交付前用一次便宜的检查就能发现问题、由当前执行者修好，优先选成本较低的路线。验收标准相同时，如果升档有望避免下游返工，或让被卡住的任务提前开工，而且收益值得额外开销，就在预算内升档。[何时值得升档](skills/codex-subagent-routing/references/profiles.md#when-efficiency-justifies-a-more-expensive-route)

目标只对本次调用生效，不改变权限、验收标准、所选模型池或直接父代理的上限。个人配置的偏好见[默认路由策略](#默认路由策略)。

## 自定义路由

路由策略规定允许的模型与推理档位以及调用者上限；原生角色文件规定职责和指令。安装不会激活两者。Full 模式包含示例和[自定义指南](skills/codex-subagent-routing/references/customization.md)；选择与校验规则见[策略契约](skills/codex-subagent-routing/references/profiles.md)。用户策略应放在已安装技能包之外并显式选择；无效选择应报出，不得静默回退。

Claude Code 需要显式配置供应商模型池，不应根据别名推断模型映射。未激活的策略或角色草稿参见[配置指南](skills/codex-subagent-routing/references/configuration-guide.md)。

## 内置模型策略

[Codex 个人策略](skills/codex-subagent-routing/profiles/codex-personal.toml) 是项目偏好，不是官方模型排名，也不保证账户可用。

| 子代理模型 | 允许的推理强度 |
| --- | --- |
| Luna（`gpt-6-luna`） | `max` |
| Terra（`gpt-6.1-terra`） | `medium`、`high`、`xhigh`、`max` |
| Sol（`gpt-6.2-sol`） | `high`、`xhigh` |
| Astra（`gpt-6.3-astra`） | `medium`、`high`、`xhigh` |
| 旧版 Sol（`gpt-6.1-sol`），保留用于仓库问答 | `max` |
| MiniMax M4（`ccs-minimax/MiniMax-M4`），可选 | `max` |
| GLM 5.4（`ccs-zhipu/glm-5.4`），可选 | `max` |

**每层都看直接父代理。** Luna 只能派 Luna，Terra 可派 Luna 和 Terra。旧版 Sol 6.1 和 Astra 6 可再派旧版 Sol。Sol 6.2 和 Astra 6.2 可派上述三者及 Sol 6.2。只有 Astra 6.3 可以派发全部五种 GPT 和两种可选外部模型。两种外部模型都不能继续派发。

使用 [CC Switch 聚合](skills/codex-subagent-routing/references/profiles.md#optional-cc-switch-workers)前，需确认用户已明确启用相应供应商，且允许将任务数据交给该供应商。范围明确的补丁和终端排障可考虑 M4，约束检查和反例推导可考虑 GLM。外部模型不可用时，先核对未完成的操作，再按原目标和验收要求[重选允许的 GPT 路线](skills/codex-subagent-routing/references/profiles.md#external-model-fallback)，不自动切到另一家外部供应商。

`gpt-6-astra` 和 `gpt-6.2-astra` 仅保留为父代理。子代理不使用 `ultra` 或 `persistent`。主代理的模型和档位保持不变。无法核实调用者，或所选策略未列出该调用者时，任务由调用者处理。

**Claude Code：** 项目提供宿主指引与角色模板，但未内置可直接派发的供应商模型池。请先[配置匹配的策略](skills/codex-subagent-routing/references/profiles.md#configure-another-model-pool)，不要从别名推断供应商映射。

## 评估路由

在仓库根目录用 Python 3.10 及以上版本运行[离线演示](eval/docs/routing-evaluation-v1/offline.md#three-minute-walkthrough)。通过 12 个预设任务，查看首次交付失败、父代理返工或费用归属争议如何影响路由比较。无需账号或私人日志。

```sh
python -B eval/routing_eval.py demo
```

打开命令输出目录中的 `report.html`。在命令末尾加上 `--incomplete`，可以查看哪些成本无法确定。演示使用虚构费用，仅随仓库源码提供。

可选的[本地采集器](eval/README.md)读取 Codex 用量元数据，生成汇总和离线图表，不评估任务结果。Full 安装将其独立文件放在 `scripts/evaluation/` 下；它需要 Python 3.10 以上版本，不联网、不调用模型，也不读取 Claude Code 日志。

用量只是证据的一部分。应比较相近任务的验收结果、失败尝试、父代理返工、延迟和完整完成成本。**模型调用占比是观测结果，不是优化目标。** 本项目未声称已有付费模型试验或本地节省实测结果。

## 使用前须知

- 路由要求宿主提供相应工具，并能核实实际生效的模型与推理强度。无法确认合规路由时，任务留在调用方。
- 安装和普通使用不会修改全局规则或权限。添加可选的 `AGENTS.md` 规则是需要明确选择的独立步骤。
- 不要分享真实会话日志、提示词、凭据或私人任务数据。分享报告前请阅读[安全与隐私说明](SECURITY.md)。

## 文档导航

| 我想要…… | 阅读 |
| --- | --- |
| 安装、验证或升级 | [Coding Agent 安装指南](README_Agents.md) |
| 准备可选的未激活策略或角色草稿 | [配置指南](skills/codex-subagent-routing/references/configuration-guide.md) |
| 理解路由流程 | [Skill 入口](skills/codex-subagent-routing/SKILL.md) |
| 自定义项目策略 | [自定义指南](skills/codex-subagent-routing/references/customization.md) |
| 配置受支持的宿主 | [宿主支持](skills/codex-subagent-routing/references/host-support.md)与[策略说明](skills/codex-subagent-routing/references/profiles.md) |
| 查看宿主行为约定 | [宿主约定](skills/codex-subagent-routing/references/host-contracts.md) |
| 了解模型偏好的依据 | [能力比较](skills/codex-subagent-routing/references/codex-capabilities.md)与[带日期的基准证据](skills/codex-subagent-routing/references/benchmark-evidence.md) |
| 分析用量或改进策略 | [评估器指南](eval/README.md)与[评估流程](skills/codex-subagent-routing/references/evaluation.md) |
| 参与贡献或报告漏洞 | [贡献指南](CONTRIBUTING.md)与[安全和隐私说明](SECURITY.md) |

## 许可证

采用 [MIT 许可证](LICENSE)，技能包内附许可证副本。本项目由社区维护，并非 OpenAI 或 Anthropic 官方组件。
