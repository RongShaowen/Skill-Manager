# Skill Manager 改版 Roadmap v2

> 状态：待实施 | 日期：2026-12-24 | 基线：v1.4.1（单一 commit，0 release）
> 适用范围：`RongShaowen/Skill-Manager` 后续所有版本
> 本文是约束性文档。任何与「0.1 硬约束」或「0.4 Never 清单」冲突的提案，须先以新 ADR 显式撤销本文件，不得静默偏离。

## 0. 基线与不降级条款

### 0.1 三条硬约束（本轮新增，不可协商）

| ID | 约束 | 可验收含义 |
|---|---|---|
| C1 | 去掉直接从 GitHub 下载 skill 的功能，**永不恢复** | 仓库内不存在任何"远程获取并写入技能目录"的代码路径、依赖、UI 入口、文档指引；且存在阻止回潮的 CI 守门 |
| C2 | 必须标明每个 skill 注册在哪个 harness 中，即**能被谁调用** | 每个被扫描到的技能都有明确且非空的 `harness_id` 与 `callable_by`；无法判定时显式标 `unknown`，不得静默猜测 |
| C3 | 要做能力域分类，如文档写作、PPT 创作等 | 存在声明式、可扩展的 taxonomy；分类与搜索/筛选/统计联动；低置信度不强制归类 |

### 0.2 继承自上一轮分析的不可降级标准

以下为上一轮弱点分析（A–E 五类）中确认必须解决、且本轮**不得因新增约束而削减**的条目：

| 来源 | 条目 |
|---|---|
| A 交付 | 补 LICENSE 文件；产出 GitHub Release 与可下载 exe/installer；版本号单一来源；CHANGELOG 独立文件；tag 与版本对齐 |
| A 交付 | README 按实际版本重写，清除已下线功能章节；文档—实现不符项归零 |
| B 工程 | 删除 marketplace 死代码（2 文件 + 12 个 i18n 键）；清除未使用定义；修正 `ui → app` 反向依赖；ruff / mypy / pytest / CI |
| B 工程 | 依赖版本锁定策略；模块依赖方向守门 |
| C 正确性 | 去重维度修正；增量索引与刷新；卡片复用替代全量重建；分类键走 label 与 i18n；去硬编码中文词典 |
| C 正确性 | `is_readonly` 下沉到 core 层强制；安装/同步的原子性与备份；删除走可恢复路径 |
| D 安全 | 路径穿越防护、文件名校验接线；**Skill 内容安全审计**；SKILL.md frontmatter lint |
| E 生态位 | 不做技能市场/包管理器重建；GUI 差异化押在"看得见的治理" |

### 0.3 术语表（消除 harness / agent / platform / source 混用）

| 术语 | 定义 |
|---|---|
| harness | 能加载并执行 `SKILL.md` 的宿主程序/工具（Claude Code、Cursor、Codex、MiMoCode 等）。**归属与可调用性的唯一单位** |
| source（旧） | v1.4.1 的目录来源名（`builtin`/`claude`/`cursor`/`discovered`…）。仅表示路径预设，**不等于** harness，v2 后降级为路径提示 |
| callable_by | 实际能读取并加载该技能目录的 harness id 列表（可多值：共享目录、符号链接、同步副本） |
| scope | 注册作用域：`user`（`~` 下全局）、`project`（项目内）、`global`（系统级内置） |
| evidence | 该 harness 归属的证据等级：`verified`（有官方依据）/ `inferred`（由路径推断）/ `unknown`（无法判定） |
| category | v2 起专指**能力域分类**（文档写作、PPT 创作…）。v1 的同名字段（来源维度）重命名为 `origin_scope` |
| registry | 声明式 harness 清单，单一事实来源，取代散落在 `paths.py` 的硬编码预设 |

### 0.4 Never 清单（明确不做）

1. **永不恢复**任何形式的远程技能获取：GitHub 仓库 URL、.zip 直链、tag/release、子路径、镜像站、内置兜底列表、技能市场/商店、registry 拉取式安装。
2. 技能获取/安装入口的 UI 按钮、命令、CLI 参数或配置项一律不得存在。
3. 不修改用户技能目录内的原始文件（治理端全程只读；用户覆盖与分类结果只写 `~/.skill_manager/`）。
4. 不把 `inferred` / `unknown` 包装成 `verified`；不以"目录名像"冒充"确认可调用"。
5. 不重建包管理器或技能市场（该生态位已被 CLI-first 方案占据）。
6. 不因删除下载功能而降低 0.2 中任何一项工程/安全/交付标准。

---

## 1. 目标架构

### 1.1 定位重述

由「本地技能浏览器 + URL 下载器」转为**纯本地的 Skill 治理控制台**：发现 → 归属标注 → 能力分类 → 风险审计 → 跨 harness 同步编排。技能从何而来不再由本工具回答；本工具回答的是"我机器上有哪些技能、各自注册在哪个 harness、谁能调用、属于哪类能力、有没有风险"。

C1 的收益是架构级减负：v1.4.1 的下载攻击面（重定向协议降级、Zip Slip、Zip Bomb、未接线的文件名校验、假的"可取消下载"、覆盖式 `rmtree` 安装）随功能删除而**整体归零**，优于逐项修补。但安全标准不降：路径安全校验保留并接线到同步/审计路径，内容审计升级为对**存量技能**的持续检测。

### 1.2 Harness Registry（C2 的单一事实来源）

新增 `core/harness_registry.py` + `data/harnesses.yaml`，取代 `paths.py` 中 15 条硬编码预设：

```yaml
version: 1
harnesses:
  - id: claude_code
    label_key: harness.claude_code
    kind: cli
    roots:
      - {scope: user,    pattern: "~/.claude/skills/*"}
      - {scope: project, pattern: "{project}/.claude/skills/*"}
    evidence: verified
    evidence_ref: "Claude Code 官方 skills 目录"
    writable: true
    sync_target: true
    invocation_style: slash   # slash | mention | natural_language | none
  - id: mimocode_builtin
    label_key: harness.mimocode_builtin
    kind: agent
    roots:
      - {scope: global, pattern: "~/.local/share/mimocode/builtin_skills/*/skills/*"}
    evidence: verified
    evidence_ref: "MiMoCode 内置技能目录"
    writable: false
    sync_target: false
    invocation_style: slash
```

必备字段：`id`、`label_key`、`kind`、`roots[{scope, pattern}]`、`evidence`、`evidence_ref`、`writable`、`sync_target`、`invocation_style`。
规则：
- `evidence` 为 `verified` 必须填 `evidence_ref`，否则 CI 拒绝；v1.4.1 中标为 speculative 的 GitHub Copilot 路径、`~/.mcp/skills`、`~/.continue/skills`、`~/.aider/skills` 一律降为 `inferred`，不得宣称确认可调用。
- 新增 harness 只需改 YAML，不改代码；registry 有 schema 校验与版本字段。
- **调用方式由 registry 生成**：`invocation_style` 取值 `slash`（`/<skill-name>`）/ `mention`（如 Codex 的 `$<skill-name>`）/ `natural_language`（自然语言点名，如 Gemini CLI，不得伪造斜杠命令）/ `none`（无直接调用入口，只展示可用性）。详情页的调用方式文案与一键复制内容一律由该字段生成，UI 不得硬编码各工具的命令格式；新增 harness 时必须同时声明其调用方式及官方依据（写入 `evidence_ref` 或同目录说明）。
- **project 作用域**必须纳入：`{project}` 由已打开/已登记的项目根列表展开，补齐 v1.4.1 只扫 `~` 的重大盲区。

### 1.3 SkillInfo v2 数据模型（C2 落点）

```python
@dataclass
class SkillInfo:
    id: str                      # 由 (harness_id, scope, name, content_hash) 派生
    name: str
    description: str
    path: str
    harness_id: str              # 主注册 harness；无法判定时为 "unknown"
    harness_label: str           # i18n 后的显示名
    callable_by: list[str]       # 所有可调用的 harness id（可多值）
    scope: str                   # user | project | global
    evidence: str                # verified | inferred | unknown
    origin_scope: str            # 归属三类：shared（共用）/ bundled（harness 自带）/ installed（我安装的）；由旧 category 值迁移：cross_platform→shared、native→bundled、installed→installed
    category: str | None         # 能力域一级域 id；未判定时 None（显式展示"未分类"）
    tags: list[str]
    category_confidence: float
    category_source: str         # frontmatter | rules | user_override | unknown
    version: str
    license_: str
    platforms: list[str]
    files: list[str]
    size: str
    content_hash: str
    is_readonly: bool            # 由 registry.writable 推导，core 层强制
```

关键约束：
- `harness_id` / `callable_by` **100% 覆盖**，无空值；`unknown` 是显式状态且在 UI 显示"未识别的 harness（可手动指定）"。
- `callable_by` 为多值：共享目录、符号链接、`sync_skill()` 产生的副本都要被识别；解析符号链接后按 registry 反查。
- 旧 `category` 语义迁移到 `origin_scope`，**不复用同名新字段**，避免统计/筛选/i18n 语义污染（上一轮"文档与实现不符"的同类风险）。
- `is_readonly` 由 registry 推导，且 `delete_skill()` 内二次强制校验，不再只靠 `skill_detail.py` 的 UI 隐藏按钮。

### 1.4 能力域 Taxonomy（C3 落点）

新增 `data/taxonomy.yaml`，声明式、可扩展，一级域示例（覆盖用户点名的两类）：

| id | 中文标签 | 典型技能 |
|---|---|---|
| doc_writing | 文档写作 | docx、markdown、internal-comms、changelog-generator |
| presentation | PPT 创作 | pptx、slides、dashiai-ppt、html-to-video |
| spreadsheet | 表格与数据 | xlsx、lark-sheets、lark-base |
| code_engineering | 代码与工程 | modern-python、tdd、qa、webapp-testing |
| design_frontend | 设计与前端 | frontend-design、design-blueprint |
| research | 研究与检索 | deep-research、arxiv、research-paper |
| collab_office | 协作与办公 | lark-im、lark-calendar、lark-approval、lark-mail |
| media_content | 多媒体与内容 | canvas-design、copywriting、seo-audit |
| security_audit | 安全与审计 | skill-audit、playwright-trace |
| ops_runtime | 系统运维 | loop、mcp、encoding-fix |
| unclassified | 未分类 | 兜底，必须可见可筛 |

归类优先级（高→低）：**用户覆盖** → frontmatter 的 `category`/`tags` 扩展字段 → 关键词规则（基于 `name`/`description`，输出置信度） → `unclassified`。用户手动更正的分类是最高优先级，重新扫描与规则更新都不得覆盖它；只有用户再次手动修改或显式清除覆盖时才变化。
- 置信度低于阈值（如 0.6）**不得强制归类**，落 `unclassified`，避免不实标注。置信度与命中依据是分类引擎的诊断信息，只记录在日志/调试视图，**不出现在详情主区**（见 UI-REVIEW-v4 §2）；详情只展示分类标签本身，用户可手动更正（更正即用户覆盖，优先级最高）。
- 用户覆盖持久化到 `~/.skill_manager/overrides.json`（带 config schema version），**不写技能原文件**。
- 去掉 `_CN_MAP` 45 条硬编码短语；i18n 只负责 UI 文案与标签，不伪造"翻译"。
- `category` 与 `origin_scope` / `harness_id` 正交，侧栏改为**分类 × harness 双维筛选**，统计与搜索同步支持。

### 1.5 只读治理边界

| 允许写 | 禁止写 |
|---|---|
| `~/.skill_manager/`（配置、覆盖、索引缓存、审计报告、日志） | 技能目录内任何文件 |
| 用户显式发起的"注册/注销同步"目标目录（带备份） | 自动安装、自动更新、自动替换 |

`sync_skill()` 重新定义为**注册/注销到 harness**：操作前展示"当前 callable_by → 变更后 callable_by"矩阵，用户确认后执行；沿用临时目录 + 原子替换 + `.bak` 备份，失败可回滚。

---

## 2. Roadmap（P0 → P3）

每阶段动作均标注对应约束/上一轮弱点，验收为可机械核对的条目。

### P0 止血：可交付基线 + C1 落地

| ID | 动作 | 对应 | 验收 |
|---|---|---|---|
| P0-1 | 删除 `core/downloader.py`、`ui/download_dialog.py`；`app.py` 移除下载按钮与 `_open_download`/`_on_download_complete` | C1 | 全仓 grep 无 `download_skill`/`DownloadDialog`/`btn_download`/`iter_content`/`ZipFile` 外部解压 |
| P0-2 | `requirements.txt` 移除 `requests`；`utils/security.py` 仅保留 `sanitize_path`/`is_safe_filename` 并接线到同步/审计 | C1 | 依赖树无网络客户端库；安全函数 0 处未调用定义 |
| P0-3 | 删除 marketplace 死代码 2 文件 + 12 个 i18n 市场键 + 下载相关 i18n 键 | C1 / B | 死代码占比 0；i18n 键无孤儿 |
| P0-4 | 新增 `docs/adr/0001-no-remote-skill-fetch.md`（决策、理由、替代方案、后果），标注"仅可由新 ADR 显式撤销" | C1 永不恢复 | ADR 存在且状态 Accepted |
| P0-5 | CI 守门 `scripts/check_no_fetch.py`：扫描网络库导入、下载类符号、下载按钮键；例外需 `# no-fetch-exception: <理由>` 且计数受控 | C1 永不恢复 | CI 对注入的测试样例能 fail |
| P0-6 | README 重写：删 4.1/4.2 安装包获取、6.8、8 中下载相关条目、11 中下载 FAQ、目录与更新日志对应项；改为"仅源码/安装包运行" | C1 / A | 文档—实现不符项 = 0 |
| P0-7 | 补 LICENSE（MIT）、CHANGELOG.md、tag 对齐；版本号收敛到 `_version.py` 单一来源（`app.py`/`installer.iss`/UA/README 全部引用） | A | 四处版本号一致；API `license` 非 null |
| P0-8 | GitHub Actions：lint（ruff/mypy）→ pytest → build exe → build installer → 自动 Release 产物（附 `SHA256SUMS`）。P0 产物**未做 Windows 代码签名**，首次运行会触发 SmartScreen 提示：这是 P0 的已知取舍，须在 Release notes 与 README 安装章节明示并给出校验方法；签名方案（证书/云签名服务）单独评估，不阻塞 P0 | A | CI 全绿且产出可下载 exe + installer + SHA256SUMS；Release notes 含未签名说明与校验步骤 |
| P0-9 | `is_readonly` 下沉：`delete_skill()` 内校验；删除改可恢复（回收站/备份目录） | C | core 层绕过删除内置技能的测试必须失败 |
| P0-10 | 删除攻面归零说明写入安全文档；保留路径穿越/文件名校验用于同步与审计 | C1 / D | 安全文档无"已修复下载漏洞"式不实表述 |
| P0-11 | 界面主题改版落地：按 UI-REVIEW §6/§9.1 将 `ui/theme.py` 深色科技风令牌替换为暖纸底/单一主色工作台主题，来源色 15→5 语义色族，侧栏 224/详情 348，外观模式改 light，清除组件写死色值（2026-12-24 决策：随 v2.0.0 发布，不推迟到 P1） | E / 交付 | 全仓无旧深色令牌与写死色值残留；COLORS 键引用完整性有测试守门；Windows 截图对照 prototype-p0-v2 |

### P1 夯实：C2 / C3 数据模型与正确性

| ID | 动作 | 对应 | 验收 |
|---|---|---|---|
| P1-1 | 落地 `harnesses.yaml` + `harness_registry.py`（schema 校验、evidence 校验、project 作用域展开） | C2 | `verified` 项 100% 有 `evidence_ref`；speculative 路径全部 `inferred` |
| P1-2 | `SkillInfo` v2 迁移；旧 `category` → `origin_scope`，枚举值同步迁移 `cross_platform→shared`、`native→bundled`、`installed→installed`（三类互斥穷尽，见 UI-REVIEW-v3 §2）；新增 `id`/`harness_id`/`callable_by`/`scope`/`evidence`/`content_hash` | C2 | 数据迁移测试覆盖旧配置；`config.json` 带 schema version |
| P1-3 | `callable_by` 多值解析：符号链接 realpath 反查、共享目录、同步副本识别 | C2 | 共享目录技能返回 ≥2 个 harness 的用例通过 |
| P1-4 | 去重改为 `(harness, scope, name)`；同名不同 harness 保留并标"多注册/冲突"，不删除 | C2 / C(上一轮去重 bug) | 同名跨 harness 技能同时出现在结果中 |
| P1-5 | 落地 `taxonomy.yaml` + 归类引擎（**用户覆盖 → frontmatter → 规则 → 未分类**）；置信度与命中依据只写入日志/调试信息，不进入产品界面 | C3 | 分类覆盖率 ≥90%；低置信度 0 个强制归类；用户覆盖在重新扫描后保持不变（回归用例） |
| P1-6 | 用户覆盖持久化 `overrides.json`，只读技能目录 | C3 / 1.5 | 归类后技能目录 mtime/hash 不变 |
| P1-7 | UI 双维筛选（分类 × harness）；详情主区只展示用户决策所需信息：分类标签、可用/不可用 harness 矩阵、每个可用 harness 的调用方式（由 registry `invocation_style` 生成，支持一键复制）；归属依据/路径/文件清单/版本/大小收进默认折叠的「技术信息」；分类置信度与命中依据不进入产品界面；`unknown` 归属可见且可手动指定；同步入口文案为「同步到其他工具…」并带说明弹窗（本地复制，非下载/云同步/自动更新，目标同名将被替换） | C2 / C3 | 每个卡片与详情均可回答"能被谁调用、怎么调用"；详情主区无置信度/命中依据等诊断信息；同步目标由 registry 生成，不在 UI 写死 |
| P1-8 | 修正 `ui → app` 反向依赖（版本注入）；分类/来源键全部走 label + i18n | B / C | 依赖方向 CI 检查通过；UI 无原始英文键 |
| P1-9 | 索引缓存 + watchdog 增量刷新 + 手动刷新按钮；卡片复用（非全量重建） | C | 118 技能首屏 ≤1.5s；防抖内复用命中率 ≥90% |
| P1-10 | 单测 ≥20 例（registry、扫描、去重、归类、路径安全、只读、迁移）+ 分支覆盖 ≥70% | B | pytest + coverage 达标 |
| P1-11 | 侧栏可收起与交互对称性：搜索可清除、筛选可撤销、详情可关闭、弹窗 Esc/遮罩关闭且焦点归还触发元素、选中项跟随列表；归属三类（shared/bundled/installed）互斥穷尽，点击归属在侧栏展开全部 harness 明细，「我安装的」给能用/不能用双列（见 UI-REVIEW-v3 §4、UI-REVIEW-v4 §5） | C2 / B | 对称性清单逐项可操作且有键盘路径；归属计数之和 = 技能总数 |

### P2 差异化：审计与治理能力

| ID | 动作 | 对应 | 验收 |
|---|---|---|---|
| P2-1 | Skill 内容安全审计：静态扫 `scripts/`、危险命令/网络请求/敏感路径、prompt injection 特征、来源信誉；输出风险分级报告 | D | 夹具中含恶意脚本的技能被标高危 |
| P2-2 | 审计触发点由"安装前检查"改为"存量审计 + watchdog 变更检测"（因 C1 已无安装入口） | C1 / D | 新增/改动技能自动触发重审 |
| P2-3 | SKILL.md frontmatter lint：`name`/`description` 必填、长度、500 行渐进加载规范、引用路径存在性 | D | 不合格样本产出可读 lint 报告 |
| P2-4 | 同步升级为"注册/注销到 harness"，展示 callable_by 变更矩阵 + 备份/回滚 | C2 / 1.5 | 中断/失败可完整回滚 |
| P2-5 | 跨 harness 同名冲突检测、版本差异对比、孤儿/重复技能盘点 | C2 / E | 生成可导出的治理清单 |
| P2-6 | 审计报告与索引落在 `~/.skill_manager/`，支持导出（JSON/CSV） | 1.5 | 导出结构有 schema 与版本 |

### P3 定位：可视化治理端

| ID | 动作 | 对应 | 验收 |
|---|---|---|---|
| P3-1 | 治理看板：分类分布 × harness 覆盖矩阵 × 风险热度 | C2 / C3 / E | 一屏回答"有哪些/谁能用/哪类/风险" |
| P3-2 | 跨平台：`os.startfile` 抽象已有基础，补 macOS/Linux 构建与 CI matrix | A / E | 三平台 CI 构建通过 |
| P3-3 | 团队/企业治理：策略文件、审计基线、审批留痕（只读，不承担分发） | E | 策略违规可拦截同步操作 |
| P3-4 | 性能与规模：15+ harness × project 作用域下增量索引常驻内存上限与扫描耗时指标 | C | 明确指标并纳入 CI 基准 |

---

## 3. 验收总表（约束与讨论覆盖矩阵）

| 检查项 | 落点 | 状态 |
|---|---|---|
| C1 去掉 GitHub 下载且永不恢复 | P0-1~6、ADR、CI 守门、0.4 Never | 已覆盖 |
| C2 标明 harness / 能被谁调用 | 1.2、1.3、P1-1~4/7、P2-4/5 | 已覆盖 |
| C3 能力域分类 | 1.4、P1-5~8、P3-1 | 已覆盖 |
| A 交付断裂（LICENSE/Release/版本/history） | P0-7/8、CHANGELOG、tag | 已覆盖 |
| B 工程（死代码/依赖方向/CI/lint/test） | P0-3/8、P1-8/10 | 已覆盖 |
| C 正确性（去重/增量/卡片/只读/i18n） | P1-4/8/9、P0-9 | 已覆盖 |
| D 安全（路径校验/内容审计/lint） | P0-2/10、P2-1~3 | 已覆盖 |
| E 生态位（不重建市场、治理差异化） | 0.4-5、P2-5、P3-1/3 | 已覆盖 |
| 上一轮 P2「增强 GitHub 安装」建议 | 本轮 **显式撤销**，见轮1-发现1 | 冲突已消除 |
| 上一轮 P0「真取消下载 / 重定向校验 / Zip 防护」 | 随 C1 攻击面归零而消解，非降标，见 P0-10 | 已说明 |
| 不降低 0.2 全部条目 | 逐行对照，无删减 | 已核对 |

---

## 4. 迭代自检记录

### 轮 1：与既有讨论的冲突与语义漏洞

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 1 | 新约束 vs 上一轮结论 | 上一轮 P2 明确建议"支持 GitHub tag/release/子路径/多源批量安装"，与 C1 直接冲突 | 显式撤销该建议，写入 0.4 Never 与覆盖矩阵"冲突已消除" |
| 2 | "永不恢复"是否可机制化 | 仅口头约束，无守门，未来极易回潮 | 增加 ADR（P0-4）+ CI 静态守门与例外白名单（P0-5） |
| 3 | 依赖清理彻底性 | `requests` 除 downloader 外仍被 marketplace 死代码引用，且审计/元数据探测可能重新引入网络 | 明确"全线只读本地、网络能力归零"，P0-2/P0-3 联动删除 |
| 4 | 安全标准是否被"删功能"稀释 | 下载相关修复项消解后，可能被误读为降低标准 | P0-10 明确"攻击面归零 ≥ 逐项修补"，0.2/0.4-6 立不降级条款 |
| 5 | 字段命名冲突 | v1 的 `category` 是来源维度，C3 要的是能力域，同名复用会污染统计/筛选/i18n | 旧字段重命名 `origin_scope`，新 `category` 专指能力域（1.3） |
| 6 | harness ≠ source | 旧 `source` 是目录名，递归发现的 `discovered` 完全丢失归属 | 建立 registry，`unknown` 为显式态（1.2/1.3） |
| 7 | 单一归属假设 | 共享目录/符号链接/同步副本会被多个 harness 读取 | `callable_by` 设计为列表（1.3、P1-3） |
| 8 | 未验证路径的可信度 | 15 预设含 speculative 项，直接宣称"可调用"会重蹈文档—实现不符 | 引入 `evidence` 三级 + `evidence_ref` 校验（1.2） |
| 9 | 分类实现方式 | 沿用 `_CN_MAP` 硬编码会重复上一轮已批判的问题 | 声明式 taxonomy + 置信度 + 用户覆盖（1.4） |
| 10 | 验收可测性 | 初稿验收多为"文档对齐"等主观表述 | 全部改为可机械核对条目（各阶段验收列 + 第 3 节矩阵） |

### 轮 2：交叉影响、迁移与盲区

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 11 | 数据模型迁移 | SkillInfo v2 改字段会破坏 UI/统计/i18n，且旧 `config.json` 无版本 | P1-2 增加迁移测试与 config schema version |
| 12 | 去重与 C2 的冲突 | `_deduplicate_by_version()` 按 basename 全局去重，恰好会删掉"同名注册在多个 harness"这一 C2 要展示的信息 | P1-4 改为 `(harness, scope, name)` 去重，多注册标冲突不删除 |
| 13 | project 作用域盲区 | v1 只扫 `~`，项目级 `.claude/skills` 等完全遗漏，"能被谁调用"不完整 | registry `roots` 区分 scope，`{project}` 展开（1.2） |
| 14 | 同步功能的语义漂移 | `sync_skill()` 本质改变 callable_by，初稿未纳入 harness 模型 | 重定义为注册/注销 + 变更矩阵（1.5、P2-4） |
| 15 | 100% 标注 vs 无法判定 | C2 要求"必须标明"，但确实存在判不出的技能；留空即违约，猜测即不实 | `unknown` 显式态 + UI 可手动指定（1.3、P1-7） |
| 16 | 分类"必须做" vs 不实标注 | 强行给低置信度技能归类会制造不实信息 | 阈值 + `unclassified` 可见可筛 + 归类依据（1.4、P1-5） |
| 17 | 审计触发点 | C1 后无"安装前"环节，原审计设计失去触发点 | 改为存量审计 + watchdog 变更检测（P2-2） |
| 18 | 守门例外滥用 | 全仓禁网络导入可能误伤测试夹具/文档字符串 | 例外注释 + 计数受控 + 测试样例验证能 fail（P0-5） |
| 19 | 规模与性能 | 15+ harness × project 作用域令扫描规模上升，索引/卡片问题被放大 | P1-9 量化指标、P3-4 纳入 CI 基准 |
| 20 | 不降级复核 | 初稿为容纳新约束，隐含削减了上一轮 P0 的若干工程项 | 补 0.2 不可降级条款并逐行对照（第 3 节） |

### 轮 3：完整性、术语与终检

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 21 | 讨论覆盖是否穷尽 | 上一轮 5 类弱点需逐条确认"已处理"或"显式不适用"，否则易漏 | 新增第 3 节覆盖矩阵，含"冲突已消除""攻击面归零"两类显式结论 |
| 22 | 术语一致性 | harness / agent / platform / source 混用会导致 C2 实现歧义 | 新增 0.3 术语表 |
| 23 | 只读边界 | C1/C3 的用户覆盖、审计导出若不约束写入位置，可能污染技能资产 | 新增 1.5 读写边界表，0.4-3 立约束 |
| 24 | 破坏性变更回滚 | 删文件、改数据模型、同步覆盖均需回滚路径 | P0-9、P1-2、P2-4 明确备份/迁移/回滚 |
| 25 | Roadmap 可执行性 | 阶段缺依赖与状态字段，难以跟踪 | 每动作带 ID / 对应项 / 可测验收；P0→P1→P2→P3 依赖顺序固定 |
| 26 | 文档自身可追溯 | 迭代过程无留痕则无法验证"至少 3 轮" | 本节 3 轮记录 + 第 5 节终检判定 |

### 终检判定

- 三条新约束：均有数据模型落点、实现动作、守门机制与可测验收，无悬空。
- 与既有讨论：1 处冲突已显式撤销，1 组修复项因攻击面归零而消解并说明非降标，其余逐条覆盖。
- 标准水平：0.2 全部条目保留，新增 26 项自检修正，无一项以"降低要求"方式收敛范围。
- 结论：**通过**，可交付。

---

## 5. 风险与回滚

| 风险 | 缓解 |
|---|---|
| C1 删除后用户失去导入途径 | 在 README 明确本工具不承担获取，引导至各 harness 原生机制；不提供任何替代下载入口 |
| registry 中 `inferred` 项被误当作事实 | UI 强制显示证据等级与依据，CI 校验 `verified` 必须有 ref |
| SkillInfo v2 迁移破坏旧配置 | config schema version + 迁移测试 + 旧版配置只读兼容 |
| 分类误判影响治理决策 | 置信度阈值 + 依据可查（日志/调试，不占详情主区）+ 用户覆盖（最高优先级）+ `unclassified` 兜底 |
| CI 守门过严阻断合法改动 | 例外注释白名单 + 计数上限 + 新 ADR 显式撤销通道 |
