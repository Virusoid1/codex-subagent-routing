# 子代理路由

[English](README.md) | 简体中文

这是一个帮助 **Codex 或 Claude Code 为不同任务选择合适子代理**的 Skill，让每个子代理不必都使用相同的模型和推理强度。

当主代理把实现、排查或审查工作交给子代理时，这个 Skill 指导它选择角色、任务技能、模型和推理档位。目标是在结果质量、耗时和总完成成本之间做合理取舍，成本也包括重试和主代理接手返工的部分。

**项目亮点**

- **按任务选模型：** `quality`、`balanced`、`efficiency` 三档指导模型与推理档位选择，主代理（包括 Ultra）保持不变。
- **默认轻量：** 基于 Markdown，无需额外路由服务；精简安装即可使用，全量包按需补充评估和配置资源。
- **策略与角色可定制：** 分别管理模型/档位限制和原生角色指令，不会自动启用自定义配置。
- **本地评估：** 离线分析 Codex 用量，结合验收、返工和总成本判断路由，而非追求模型调用占比。

[默认路由策略](#默认路由策略) | [项目包含什么](#项目包含什么) | [自动路由](#通过-agentsmd-自动使用路由) | [快速开始](#快速开始) | [选择目标](#选择目标) | [自定义路由](#自定义路由) | [文档导航](#文档导航)

## 默认路由策略

在 Codex 中，没有选择自定义策略时：

- **默认目标为 `efficiency`。** 在 `balanced` 和 `efficiency` 下，预期行为已知或容易查证、范围明确的编程与调查，优先选 Terra `high`。宿主支持时，规则明确、容易核对的机械修改可用 Luna `max`。解读给定材料可用 Terra `medium`，梳理相互影响的约束可用 `xhigh`，需要给出一套完整且可检验的推导时再考虑 `max`。
- **Sol 6.2。** 跨组件问题有多种解释，且能用一次针对性检查区分时，选 `high`。成本敏感的高强度任务优先选 `xhigh`，例如后一步排查依赖前一步的结果。只有预算敏感、且主要按补丁质量验收时才考虑 `max`。若要回答仓库中未明确写出的行为，也可考虑 Sol 6.1 `max`。
- **Astra 6.2。** 判断范围明确、时限紧，而且有具体理由选 Astra 时，可用 `medium`。判断错误会导致昂贵返工、预算又允许时，直接选 `high`。如果多个这类决策相互依赖、必须一起推演才能验证，选 `xhigh`，这也是子代理上限。[查看所有模型与档位的选择条件](skills/codex-subagent-routing/references/profiles.md#personal-effort-choices)
- **主代理保持不变，包括 Ultra。** 子代理遵守直接父代理的模型上限，不使用 Ultra。
- **精简版与全量版使用相同的路由策略。** 全量版增加评估和自定义资源，不改变默认行为。

具体规则见[目标档位](#选择目标)和[允许的模型与推理档位](#内置模型策略)。显式选择的自定义策略会替换这些默认值；Claude Code 需要另行明确配置模型池。

这些偏好参考了[2026-11-19 核查的 Sol 与 Astra 资料](skills/codex-subagent-routing/references/benchmark-evidence.md#astra-and-sol-evidence-checked-2026-11-19)；本地效果仍未验证。Terra 是此策略中 Luna 的上位替代。编程默认 `high` 是用户选择的偏好；官方建议从 `medium` 开始。[2026-10-27 核查的资料](skills/codex-subagent-routing/references/benchmark-evidence.md#terra-evidence-checked-2026-10-27) 尚不能证明本地质量、延迟或成本改善。

## 项目包含什么

| 组成 | 用途 |
| --- | --- |
| **路由 Skill** | 在派发前，指导主代理选择子代理角色、任务技能、模型和推理档位。 |
| **路由策略** | 规定允许的子代理模型、推理档位和直接父代理上限。它与原生角色文件分开；角色文件描述子代理的职责和指令。 |
| **本地评估器** | 完整安装包含一个读取 Codex 用量元数据的独立评估器；它不读取 Claude Code 日志。 |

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

安装器默认只预览，不写入文件或创建目录。目标的父目录必须已存在，且目标必须位于源代码检出目录之外。检查解析后的目标路径、文件清单和计划指纹；应用时必须带上该预览的指纹，计划输入变化后应重新预览。只有当用户原请求已授权这个确切的目标路径和模式时，才能应用预览，否则应先询问。写入仅限尚不存在的目标。宿主路径、命令和验证步骤见 [Agent 安装指南](README_Agents.md)。

> [!IMPORTANT]
> 安装不会修改全局设置、代理指令，不会激活角色或选择自定义策略。开始路由前，确认宿主实际支持所选策略中的模型和推理强度。

根据 2026-10-27 核查的[官方模型文档](https://learn.chatgpt.com/docs/models)，GPT-6.1 Terra 需要 **Codex CLI 0.159.0 或以上**。这一模型版本要求不代表完整兼容性保证；[文档最低要求与实际观察范围](README_Agents.md#check-host-compatibility)分别列出。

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

| 目标 | 优先考虑 |
| --- | --- |
| `quality` 高质量 | 在预算与延迟限制内，优先考虑首次交付可靠性和相关质量。 |
| `balanced` 平衡 | 综合考虑质量、延迟和总完成成本。 |
| `efficiency` 节省 **（默认）** | 在相同必要验收标准下，优先降低总完成成本。 |

目标只对本次调用生效，不改变权限、验收标准、所选模型池或直接父代理的上限。个人配置的偏好见[默认路由策略](#默认路由策略)。

## 自定义路由

如果 Codex 项目需要单独的模型池或调用者上限，Full 模式包含一个未激活的示例 `profiles/codex-custom.example.toml` 和一份[自定义指南](skills/codex-subagent-routing/references/customization.md)。Minimal 模式两者都不包含；已有用户策略仍可通过核心[策略契约](skills/codex-subagent-routing/references/profiles.md)使用。若要借助示例和指南新建策略，请使用 Full 包或可信源码检出。可将示例复制到目标项目的 `routing-policy.toml`，再修改文档规定的字段。两种安装模式都不会自动创建或选择项目策略。请将用户自己的策略副本放在已安装技能包之外，并在技能调用中显式指定，或在项目现有的 `AGENTS.md` 路由规则中增加一条简短说明。技能不会按文件名自动发现策略。任务偏好应写在普通项目指令中，不要添加未文档化的 TOML 字段。

示例的子代理模型池仍只有 Luna/max 和 Sol/high 或 xhigh。Terra 仅作为调用者，可以派发 Luna；示例不会继承个人默认策略中允许 Terra 作为子代理的设置。

原生角色文件与路由策略分开：策略规定模型/档位限制和调用者上限，角色描述子代理的职责和指令。Full 模式额外提供角色模板和[配置指南](skills/codex-subagent-routing/references/configuration-guide.md)；Minimal 模式仍可在技能包外创建或自定义用户自己的原生角色。安装模板不会注册或激活角色。已验证且合规的继承设置或角色固定设置无需重复显式覆盖；宿主契约和调用者上限仍然适用。

显式指定的任务策略优先于项目选择；两者都没有时才使用内置 Codex 默认策略。更高层级的限制和调用者上限始终适用。显式目标只改变本次调用所选策略的默认目标，不会改变模型池或约束。策略无效时应报告问题，不要静默回退。字段校验和路径解析见[自定义指南](skills/codex-subagent-routing/references/customization.md)。

## 内置模型策略

[Codex 个人策略](skills/codex-subagent-routing/profiles/codex-personal.toml) 是项目偏好，不是官方模型排名，也不保证账户可用。

| 子代理模型 | 允许的推理强度 |
| --- | --- |
| Luna（`gpt-6-luna`） | `max` |
| Terra（`gpt-6.1-terra`） | `medium`、`high`、`xhigh`、`max` |
| Sol（`gpt-6.2-sol`） | `high`、`xhigh`、`max` |
| Astra（`gpt-6.2-astra`） | `medium`、`high`、`xhigh` |
| 旧版 Sol（`gpt-6.1-sol`），保留用于仓库问答 | `max` |

**父代理上限：** Luna 只能派发 Luna；Terra 可派发 Luna 或 Terra；Sol 6.2 可派发 Luna、Terra、旧版 Sol 或 Sol 6.2；Astra 6.2 可派发模型池中的任意子代理。旧版 Sol 6.1 和 Astra 6 调用者只能派发 Luna、Terra 或旧版 Sol。每一层嵌套派发都受直接父代理的上限约束。这是策略上限，不是通用性能排名。

子代理不使用 `ultra`。此策略不改变主代理的模型或推理强度。内置调用者是 `gpt-6-luna`、`gpt-6.1-terra`、`gpt-6.1-sol`、`gpt-6.2-sol`、`gpt-6.2-astra` 和 `gpt-6-astra`；其他主代理模型需要自定义策略，否则任务留在调用方。

**Claude Code：** 项目提供宿主指引与角色模板，但未内置可直接派发的供应商模型池。请先[配置匹配的策略](skills/codex-subagent-routing/references/profiles.md#configure-another-model-pool)，不要从别名推断供应商映射。

## 评估路由

可选的[本地评估器](eval/README.md)读取 Codex 用量元数据，生成汇总和离线图表。Full 安装将其独立文件放在 `scripts/evaluation/` 下；它需要 Python 3.10 以上版本，不联网、不调用模型，也不读取 Claude Code 日志。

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
