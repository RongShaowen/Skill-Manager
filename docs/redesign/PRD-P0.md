# PRD：Skill Manager P0 发布基线（v2.0.0）

| 项 | 内容 |
|---|---|
| 文档版本 | 1.0（已通过 4 轮自检与终检） |
| 日期 | 2026-12-24 |
| 状态 | 待评审 |
| 依据 | `ROADMAP.md` 第 2 节 P0、0.1 硬约束、0.2 不降级条款、0.3 术语表、0.4 Never 清单 |
| 上游讨论 | 上一轮仓库弱点分析（A 交付 / B 工程 / C 正确性 / D 安全 / E 生态位） |
| 交付物 | 本文 + `prototype-p0.html`（P0 交付态看板原型）+ `prototype-p0-v2.html`（P0 界面视觉改版原型）。`prototype-p1-v3.html` / `prototype-p1-v4.html` 是提前探索的 **P1 目标原型**（归属透出、自动分类、调用方式），不属于 P0 验收范围 |
| 目标版本 | v2.0.0（主版本递增，标记破坏性功能移除；若维护者选 v1.5.0，FR-07 四处一致性仍须成立） |

---

## 0. 范围与立场

### 0.1 本版只做什么

P0 是**减法 + 交付基线**，共 11 项动作（P0-1 ~ P0-11），不引入面向用户的新功能（P0-11 主题改版为既有界面的视觉令牌替换，2026-12-24 决策随 v2.0.0 发布）。核心是：移除远程技能获取能力并锁死回潮路径、把仓库变成可通过 CI 自动发布的可信开源项目、把删除与只读保护变成可恢复且不可绕过的行为。

### 0.2 范围边界（越界即不合格）

| 允许 | 禁止 |
|---|---|
| 删除代码/依赖/文档/i18n 键；补工程配套；修只读与删除行为 | 实现 C2 的 harness registry / `callable_by` / evidence |
| 为 P1–P3 保留要求与预留位，不削弱其验收标准 | 实现 C3 的 taxonomy / 能力域分类 UI |
| 在 `_version.py` 落地时顺带消除 `ui → app` 反向取版本 | 实现内容审计、lint、同步矩阵、治理看板（P2/P3） |
| 为审计预留调用点（不实现逻辑） | 引入任何网络客户端库或技能获取入口 |

**关键立场**：C2/C3 的数据模型在 P1 落地；P0 既不得提前实现（会造成 roadmap 越界），也不得删除或降低其要求（会造成不降级条款违约）。原型中的"P1 预留位"必须明确标注为未启用，不得伪装成已有功能。

### 0.3 不降级条款逐条对照（ROADMAP 0.2）

| 0.2 条目 | P0 承担情况 |
|---|---|
| LICENSE / Release / CHANGELOG / 版本单一来源 / tag 对齐 | **P0 完成**（FR-07、FR-08） |
| README 重写、文档—实现不符归零 | **P0 完成**（FR-06） |
| 删除 marketplace 死代码、清除未使用定义 | **P0 完成**（FR-03）；其余未使用定义（`GlowFrame`、`category_label`、`_DISCOVERY_HINT_DIRS`、`save/remove_custom_source`）在 P0 一并清理，不降标 |
| 修正 `ui → app` 反向依赖、ruff/mypy/pytest/CI | 反向依赖随 FR-07 在 **P0 顺带消除**；lint/test/CI 框架在 **P0 建成**（FR-08）；完整单测覆盖与依赖方向 CI 检查仍在 P1-8/P1-10，要求不降 |
| 依赖版本锁定策略 | **P0 完成**（FR-02，`requirements.txt` 锁定并移除非必要依赖） |
| 去重维度、增量索引、卡片复用、分类键 label/i18n、去硬编码中文词典 | 要求保留至 P1，**P0 不提前实现、不削弱** |
| `is_readonly` 下沉 core、原子性与备份、删除可恢复 | **P0 完成**（FR-09）；同步原子性沿用既有实现，注册/注销矩阵留 P2-4 |
| 路径穿越防护、文件名校验接线；内容安全审计；frontmatter lint | 接线在 **P0 完成**（FR-02）；审计与 lint 留 P2，要求不降 |
| 不重建技能市场、治理差异化 | **P0 显式承诺**（0.4 Never、FR-04） |

### 0.4 术语

沿用 `ROADMAP.md` 0.3 术语表。本版特别强调：`harness` ≠ `source`；`category`（v2 能力域）≠ 本版仍沿用的来源维度筛选（v1 的 `category`，P1 将重命名为 `origin_scope`）。

---

## 1. 背景、目标与成功标准

**背景**：v1.4.1 有 0 release、无 LICENSE、1 次 commit 承载 6 个版本叙事、约 19% 死代码、文档与实现大面积不符（假的"可取消下载"、无效的卡片渲染优化、版本号四处打架）、`is_readonly` 仅在 UI 层、删除用 `shutil.rmtree` 永久删除。用户已定三条硬约束，其中 C1 要求去掉 GitHub 下载且永不恢复。

**目标**

| ID | 目标 |
|---|---|
| G1 | 远程技能获取能力从代码、依赖、UI、文档四个层面彻底移除，且存在阻止回潮的机制 |
| G2 | 仓库具备可信开源项目的最低交付基线（许可、版本单一来源、CI、Release、CHANGELOG、ADR） |
| G3 | 所有破坏性用户操作（删除、只读保护）在 core 层强制且可恢复，用户技能数据零丢失 |
| G4 | 文档与实现一致，消除"宣称了但没做"的不实表述 |

**成功标准（可机械核对）**

| 指标 | 阈值 |
|---|---|
| 下载攻面符号命中（`download_skill`/`DownloadDialog`/`btn_download`/`iter_content`/`ZipFile` 外部解压） | 0 |
| 依赖树中网络客户端库 | 0 |
| 死代码文件与孤儿 i18n 键 | 0 |
| 文档—实现不符项 | 0 |
| 版本号不一致处 | 0 |
| 内置技能经 core 层绕过删除 | 必须失败 |
| 删除后可恢复率 | 100% |
| CI 守门对注入的违例样例 | 必须 fail |
| Release 产物 | exe + installer 可下载 |

---

## 2. 用户与场景

| 角色 | 场景 | P0 相关诉求 |
|---|---|---|
| 现有 Windows 用户 | 日常浏览/搜索/删除/同步本地技能 | 界面不出现下载入口；删除可恢复；只读技能不可误删 |
| 新用户 / 贡献者 | 获取并运行程序 | 有 Release 产物、有 LICENSE、README 与实际一致 |
| 维护者 | 发版 | tag 触发 CI 自动构建并发布；版本号单一来源 |
| 未来审计/治理（P2 预留） | 存量技能风险检测 | 预留调用点与路径校验接线，本版不实现逻辑 |

**明确不再服务的场景**：通过本工具从 GitHub / .zip / 市场获取技能（C1）。

---

## 3. 功能需求

### FR-01 下载入口移除（P0-1）

- 删除 `core/downloader.py`、`ui/download_dialog.py`。
- `app.py` 移除 `_download_btn`、`_open_download`、`_on_download_complete`；顶栏仅保留搜索框与技能计数。
- 全仓不得存在：`download_skill`、`DownloadDialog`、`btn_download`、`iter_content`、外部来源 `ZipFile` 解压。
- **验收**：守门脚本与人工 grep 双通道 0 命中；原型顶栏无下载/市场按钮。
- **边界**：不改动 `core/manager.py` 的同步能力（同步 ≠ 获取，见 FR-02/FR-09）。

### FR-02 依赖与路径安全接线（P0-2）

- `requirements.txt` 移除 `requests`，改为锁定版本：`customtkinter==6.0.0`、`PyYAML==6.0.2`（均已核实存在于 PyPI；PyYAML 当前最新为 6.0.5，升级须走单独 PR 并在 CI 验证）。
- `utils/security.py` 仅保留 `sanitize_path()` 与 `is_safe_filename()`；删除 `validate_url()`、`ALLOWED_SCHEMES`、`MAX_DOWNLOAD_SIZE`（三者均属下载功能，保留即残留死代码）。
- 接线：`core/manager.py::sync_skill()` 用 `is_safe_filename()` 校验 `skill_name`，用 `sanitize_path()` 校验目标目录，杜绝同步路径穿越；为 P2 内容审计预留 `audit_path_safe()` 调用点（**仅预留，本版不实现审计逻辑**）。
- **验收**：`pip install -r requirements.txt` 后依赖树无网络客户端库；`is_safe_filename`/`sanitize_path` 未调用定义数 = 0；同步路径穿越用例必须被拒。
- **边界**：P0 不实现审计；预留点不得引入 `requests` 或任何网络调用。

### FR-03 死代码与 i18n 清理（P0-3）

精确清单（已按 v1.4.1 源码核对）：

| 类别 | 内容 | 数量 |
|---|---|---|
| 文件 | `core/marketplace.py`、`ui/marketplace_panel.py` | 2 |
| 市场键 | `btn_marketplace`、`marketplace_title`、`marketplace_install`、`marketplace_installed`、`marketplace_loading`、`marketplace_error` | 6 键 × 中英双语 = 12 处 |
| 下载键 | `btn_download`、`btn_cancel`、`download_title`、`download_btn`、`download_downloading`、`download_enter_url`、`download_fail`、`download_installing`、`download_success`、`download_url_label`、`download_url_placeholder`、`download_validating` | 12 键 × 中英双语 = 24 处 |
| 幽灵键 | `download_cancelled`、`download_empty`、`download_hint`、`download_https_only`、`download_progress` | 5 个被 `download_dialog.py` 调用但 i18n 未定义（`t()` 缺失时原样返回键名，用户会看到英文键名） |

- 幽灵键**无需修复**，随 `download_dialog.py` 删除而消解；PRD 显式记录，避免被误判为遗漏。
- `btn_refresh` 键**保留**（供 P1-9 手动刷新按钮使用），不得当作孤儿键删除。
- 一并清除未使用定义：`GlowFrame`、`category_label`、`_DISCOVERY_HINT_DIRS`、`save_custom_source`、`remove_custom_source`（后两者为未来自定义路径预留 API，本版无调用方，按死代码处理；P1 registry 需要时重新引入并带测试）。
- **验收**：孤儿 i18n 键 = 0；未调用定义 = 0；`btn_refresh` 仍在。

### FR-04 决策记录 ADR（P0-4）

- 新增 `docs/adr/0001-no-remote-skill-fetch.md`，字段：Status（Accepted）、Context（C1、生态位判断、下载攻面）、Decision、Alternatives Considered（保留但加固 / 仅禁 GitHub 不禁 zip / 改为市场 / 完全移除）、Consequences（正面：攻面归零；负面：不承担技能获取）、**撤销条件**：仅可由新 ADR 显式撤销，不得静默偏离。
- **验收**：ADR 存在、状态 Accepted、含撤销条件；`ROADMAP.md` 0.4 与 ADR 措辞一致。

### FR-05 CI 守门（P0-5）

- `scripts/check_no_fetch.py` 扫描 `*.py` 与 `requirements.txt`，命中以下任一即非零退出：网络客户端库导入（`requests`/`urllib.request`/`httpx`/`urlopen`）、下载类符号（`download_skill`/`DownloadDialog`/`iter_content`/`ZipFile` 外部解压）、下载按钮/对话框 i18n 键。
- 例外语法：`# no-fetch-exception: <理由>`，例外总数上限 3，超出即失败；例外不得出现在 `core/` 与 `ui/`。
- **验收**：CI 对注入的违例测试样例能 fail；合法改动不误伤。

### FR-06 README 重写（P0-6）

删除/改写清单：

| 位置 | 处理 |
|---|---|
| 目录 | 移除 6.8、6.9 残留、11 中下载/市场 FAQ 条目 |
| 4.1 / 4.2 | 删除"获取 .exe 安装包 / dist/SkillManager.exe"（仓库无 Release，属空头支票）；改为仅"源码运行"与"由 Release 获取安装包"两途 |
| 6.8 下载技能、6.9 技能市场 | 删除 |
| 8 安全机制 | 删除 HTTPS 强制、SSL 证书验证、流式下载、下载大小限制、可取消下载、无代码执行、输入验证等下载相关条目；保留 Zip Slip/Bomb 表述为**历史说明**并注明攻面已移除 |
| 11 FAQ | 删除"仅支持 HTTPS""下载后技能没出现""如何自定义技能市场"；"如何更新技能"改写为不再依赖下载重装 |
| 9 项目结构 | 移除 `marketplace.py`、`marketplace_panel.py`、`downloader.py`、`download_dialog.py`；新增 `docs/`、`scripts/`、`_version.py` |
| 13 更新日志 | **不篡改历史**：整体迁移至 `CHANGELOG.md`，保留 v1.0.0–v1.4.1 史实并追加"上述下载/市场能力已于 v2.0.0 移除"说明；README 只留指向链接 |

- 新增 `docs/SECURITY.md`（见 FR-10）并在 README 引用。
- **验收**：逐项核对删除清单；文档—实现不符项 = 0；不再出现"可取消下载"等不实宣称。

### FR-07 许可、变更日志与版本单一来源（P0-7）

- 新增 `LICENSE`（MIT，Copyright (c) 2026 MiMoCode）；新增 `CHANGELOG.md`；tag `v2.0.0` 对齐。
- 新增 `_version.py`，唯一定义 `__version__ = "2.0.0"`；`app.py`、`installer.iss`、README、`sidebar.py` 全部引用该单一来源。
- `USER_AGENT` 常量随 `downloader.py`/`marketplace.py` 删除而消解，**不再保留**（避免为对齐而复活死代码）；若未来需要 UA，必须引用 `_version.py`。
- **顺带收益**：`sidebar._get_version()` 由 `from app import __version__` 改为 `from _version import __version__`，`ui → app` 反向依赖在 P0 消除（ROADMAP 原列 P1-8，此处前移且不降低 P1-8 其余要求）。
- **验收**：四处版本号一致；GitHub API `license` 非 null；`grep -r "from app import" ui/` 为 0 命中。

### FR-08 发布流水线（P0-8）

`.github/workflows/release.yml`，由 tag push 触发，顺序固定：

`guard(check_no_fetch)` → `lint(ruff + mypy)` → `test(pytest)` → `build_exe(PyInstaller, windows-latest)` → `build_installer(Inno Setup 6)` → `release(上传 exe + installer 至 GitHub Release)`

- 任一阶段失败即中止，不得产出半成品 Release。
- Release 同时上传 `SHA256SUMS` 校验文件。P0 产物未做 Windows 代码签名，首次运行触发 SmartScreen 提示属**已知取舍**：Release notes 与 README 安装章节必须明示，并给出 SHA256 校验步骤；不得把未签名表述为已签名或已通过安全认证。签名方案单独评估，不阻塞 P0。
- **验收**：CI 全绿且产出可下载 exe + installer + `SHA256SUMS`；版本号取自 `_version.py`，与 tag 一致；Release notes 含未签名说明与校验方法。

### FR-09 只读下沉与可恢复删除（P0-9）

- `core/manager.py::delete_skill()` 内**二次强制**只读校验；P0 阶段不得依赖 P1 的 registry，判据用现有 `source in ("builtin", "compose")` 或内置路径前缀，并在注释中标注 P1 迁移到 `registry.writable`。
- 删除改为可恢复：优先调用系统回收站；回收站不可用时移至 `~/.skill_manager/trash/<timestamp>__<skill_name>/`，同时写入 `trash_manifest.json`（原路径、时间、内容摘要），提供恢复入口；**禁止** `shutil.rmtree` 永久删除。
- 确认对话框文案由"删除操作不可撤销"改为"将移至回收站/备份，可恢复"，并显示原路径。
- **验收**：core 层绕过删除内置技能的测试必须失败；删除 100% 可恢复；技能目录数据零丢失。
- **边界**：P0 不实现 UI 层恢复向导的完整交互（列入 P1），但备份与清单必须可用；原型展示确认弹窗与恢复提示。

### FR-10 安全文档与攻面归零说明（P0-10）

- `docs/SECURITY.md` 说明：v2.0.0 起不存在远程技能获取路径，下载相关攻击面（重定向协议降级、Zip Slip、Zip Bomb、覆盖式安装、假取消）**随功能删除整体归零**；保留 `sanitize_path` / `is_safe_filename` 用于同步与审计；P2 内容审计与 frontmatter lint 为后续要求。
- 禁止"已修复下载漏洞"式不实表述（功能已不存在，不是修复）。
- **验收**：安全文档无"已修复下载漏洞"类措辞；与 ADR、README 一致。

---

### FR-11 界面主题改版（P0-11）

- 按 `UI-REVIEW.md` §6 令牌与 §9.1 映射表重写 `ui/theme.py`：纸面 `#F5F2EB`、面板 `#FBF9F5`、白卡、墨色三级文字、唯一主色 `#2B59C3`、危险 `#B3402F`、成功 `#1F7A52`；删除辉光与多色强调令牌。
- 来源色 15 个归并为 5 个语义色族（深字 + 浅底，`SOURCE_BADGE_COLORS`），其余来源映射到最接近色族；分类徽章中性化；徽章字体去掉等宽。
- `app.py` 外观模式改 `light`；清除组件中写死色值；详情按钮层级改为主按钮（打开目录）/ 描边（同步）/ 危险浅底（移至回收站）；侧栏筛选选中态改主色浅底。
- 尺寸对齐 §6.4：侧栏 224、详情 348（常量 `SIDEBAR_W`/`DETAIL_W` 单一来源，禁止组件内写死）。
- **验收**：全仓无旧深色令牌（`accent_*`/`glow`/`src_*`）与写死十六进制色值残留（theme.py 除外）；所有 `COLORS[...]` 引用键均存在（测试守门，防 `bg_sidebar` 式缺键崩溃）；对比度沿用 §6.1 实算值不擅自改色；Windows 截图对照 `prototype-p0-v2.html`。
- **边界**：只换令牌与按钮层级，不做 §7 的结构性改版（自绘标题栏、Toast、空状态、详情重构）；归属/分类/调用方式界面仍属 P1（prototype-p1-v4）。

## 4. 非功能需求

| 类别 | 要求 |
|---|---|
| 安全 | 下载攻面归零；同步路径强制校验；只读保护 core 层不可绕过；删除可恢复 |
| 兼容 | 现有 `~/.skill_manager/config.json` 仍可读；用户技能目录数据零改动、零丢失；Windows 10/11 x64 |
| 性能 | 移除下载后启动无网络等待；扫描与渲染行为不劣于 v1.4.1（卡片复用/增量索引为 P1 要求，本版不劣化即可） |
| 可追溯 | ADR + CHANGELOG + tag + CI 产物；版本号单一来源 |
| 依赖方向 | 不新增 `ui → core → utils` 之外的反向依赖；P0 顺带消除 `ui → app` |
| 术语一致 | 文档与原型不把 harness/source/category 混用；P1 预留位明确标注未启用 |

---

## 5. UI 规格与原型

**原型文件**：P0 验收依据只有两个——`prototype-p0.html`（交付态看板：CI/守门/版本一致性等非 UI 需求的原型化）与 `prototype-p0-v2.html`（P0 界面外壳：暖纸底、单一主色的大众审美改版，视觉令牌见 `UI-REVIEW.md` §6）。`prototype-p0.html` 内的深色科技风界面是 v1.4.1 现行界面的历史留档，不是 P0 的视觉目标。`prototype-p1-v3.html` / `prototype-p1-v4.html` 提前探索了 P1 的归属模型、自动分类与调用方式，**仅作 P1 设计输入，不得作为 P0 实现或验收依据**；P0 工程范围以 §0.2 为准，不因原型已画出而提前实现 C2/C3。

### 5.1 元素清单（窗口 1100×700、侧栏 224px、详情面板 348px；视觉令牌按 `UI-REVIEW.md` §6 的暖纸底/单一主色，替换 v1.4.1 深色科技风，落地任务见 FR-11）

| 区域 | 元素 | P0 状态 |
|---|---|---|
| 顶栏 | 搜索框（占位"搜索技能…"）、技能计数 `当前显示 / 总数` | 保留；**无下载按钮、无市场按钮、无刷新按钮**（刷新为 P1-9）。原型示例数据 10 条，计数为 `10 / 10`，与侧栏统计、筛选数量、卡片数同源，不得出现写死的总数 |
| 侧栏 | 标题 `Skill Manager`、版本 `v2.0.0`、统计、来源筛选（全部/跨平台/平台专属/用户安装）、来源图例 | 沿用 v1 来源维度筛选，**不出现能力域分类** |
| 卡片网格 | 来源徽章 + 分类徽章 + 名称 + 描述；点击选中 | 保留 |
| 详情面板 | 名称/来源/路径/版本/大小/描述/文件列表；按钮：打开目录、删除、同步 | 只读技能显示"内置技能，不可删除"并隐藏删除/同步 |
| 删除确认弹窗 | 显示原路径 + "将移至回收站/备份，可恢复" | **P0 新增文案**（FR-09） |
| P1 预留位 | 虚线框：`harness / callable_by 标注`、`能力域分类` | 明确标注"P1 交付，本版未启用" |

### 5.2 状态与交互

- 搜索：实时过滤（300ms 防抖沿用），计数同步更新。
- 来源筛选：与搜索叠加。
- 选中卡片：详情面板联动；只读态切换按钮可见性。
- 删除：弹出可恢复确认 → 确认后模拟移入备份并提示恢复路径。
- 视图切换：「应用界面」/「交付态看板」。

### 5.3 交付态看板（把 P0 非 UI 需求原型化）

展示 CI 六阶段状态、守门脚本结果、版本号四处一致性、README 删除清单核对、Never 清单、验收指标阈值。

### 5.4 原型验证口径

P0 原型（`prototype-p0.html` 交付态看板 + `prototype-p0-v2.html` 界面外壳）仅表达 **P0 完成态**；其中任何 P1–P3 元素必须以虚线预留位或未启用标注出现，不得表现为已实现功能。P1 目标原型（`prototype-p1-v3.html` / `prototype-p1-v4.html`）是独立的设计探索产物，文件名已用 `p1` 前缀与 P0 验收原型区分；它画出的归属/分类/调用方式界面在 P1 按 ROADMAP P1-1~P1-11 实现，P0 不得提前落地，也不得据此放宽 §0.2 范围边界。

---

## 6. 交付物清单（文件级）

| 操作 | 路径 |
|---|---|
| 删除 | `core/downloader.py`、`core/marketplace.py`、`ui/download_dialog.py`、`ui/marketplace_panel.py` |
| 修改 | `app.py`、`core/manager.py`、`ui/sidebar.py`、`utils/security.py`、`utils/i18n.py`、`requirements.txt`、`installer.iss`、`README.md`、`.gitignore`（新增 `installer_output/` 忽略） |
| 新增 | `LICENSE`、`CHANGELOG.md`、`_version.py`、`docs/adr/0001-no-remote-skill-fetch.md`、`docs/SECURITY.md`、`scripts/check_no_fetch.py`、`.github/workflows/release.yml`、`.github/workflows/ci.yml`（PR 触发 lint/test/guard） |
| 迁入 | README 第 13 章 → `CHANGELOG.md` |

---

## 7. 验收矩阵

| 检查项 | 对应 | 状态 |
|---|---|---|
| P0-1 下载入口移除 | FR-01 | 已覆盖 |
| P0-2 依赖与路径安全接线 | FR-02 | 已覆盖 |
| P0-3 死代码与 i18n 清理 | FR-03 | 已覆盖 |
| P0-4 ADR | FR-04 | 已覆盖 |
| P0-5 CI 守门 | FR-05 | 已覆盖 |
| P0-6 README 重写 | FR-06 | 已覆盖 |
| P0-7 许可/CHANGELOG/版本单一来源 | FR-07 | 已覆盖 |
| P0-8 发布流水线 | FR-08 | 已覆盖 |
| P0-9 只读下沉/可恢复删除 | FR-09 | 已覆盖 |
| P0-10 安全文档 | FR-10 | 已覆盖 |
| P0-11 主题改版 | FR-11 | 已覆盖 |
| C1 永不恢复（代码/依赖/UI/文档/守门） | FR-01/02/03/04/05/06/10 | 已覆盖 |
| C2 不提前实现、不削弱要求 | 0.2、5.1 预留位 | 已覆盖 |
| C3 不提前实现、不削弱要求 | 0.2、5.1 预留位 | 已覆盖 |
| 讨论 A 交付断裂 | FR-06/07/08 | 已覆盖 |
| 讨论 B 工程（死代码/依赖方向/反向 import） | FR-03/07/08 | 已覆盖 |
| 讨论 C 正确性（只读保护/删除不可撤销/i18n 缺失键） | FR-03/09 | 已覆盖 |
| 讨论 D 安全（攻面/路径校验/审计要求保留） | FR-02/10、0.3 | 已覆盖 |
| 讨论 E 生态位（不重建市场） | FR-04、0.4 | 已覆盖 |
| ROADMAP 0.2 不降级逐条 | 0.3 全表 | 已核对 |
| ROADMAP 0.4 Never 逐条 | FR-01~06 | 已核对 |

---

## 8. 风险与回滚

| 风险 | 缓解 |
|---|---|
| 删除功能后用户失去导入途径 | README 明确本工具不承担获取，引导至各 harness 原生机制；不提供任何替代入口（C1） |
| `requirements.txt` 锁版本过严 | 锁到已验证的 6.0.0 / 6.0.2，CI 每次安装验证；升级走单独 PR |
| 守门误伤合法改动 | 例外注释 + 上限 3 + 禁止出现在 core/ui + 注入样例验证 |
| 迁移更新日志被误读为篡改历史 | CHANGELOG 保留全部史实，仅追加"能力已移除"说明（FR-06） |
| 删除改为备份后磁盘占用 | `trash_manifest.json` + 30 天清理策略（与既有日志清理一致），清理前可恢复 |
| P0 前移依赖方向修正 | 仅消除 `ui → app` 取版本这一处，P1-8 的依赖方向 CI 检查要求不降 |
| 未签名 exe 触发 SmartScreen，用户不敢运行或误判为病毒 | Release 附 `SHA256SUMS` 并在 notes/README 明示未签名与校验步骤；签名（证书或云签名服务）列入 P0 后单独评估，评估结论以 ADR 记录 |

---

## 9. 迭代自检记录

### 轮 1：与讨论、ROADMAP 的对应关系

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 1 | PRD 定位 | 初稿按"新功能 PRD"起草，与 P0 是减法/交付基线的性质不符 | 重写 0.1/0.2，明确"不引入面向用户的新功能"与越界清单 |
| 2 | C2/C3 处理 | P0 不实现 harness/taxonomy，若 PRD 不写会造成"相比讨论有遗漏"的误判；若提前实现则越界 | 0.2 边界表 + 0.3 不降级对照 + 5.1 P1 预留位，三者共同锁定 |
| 3 | P0-2 安全函数 | `utils/security.py` 还有 `validate_url`/`ALLOWED_SCHEMES`/`MAX_DOWNLOAD_SIZE` 属下载功能，ROADMAP 只说"仅保留两个"，未点名删除项 | FR-02 明确删除三项，避免残留死代码 |
| 4 | P0-2 "接线到审计" | 审计是 P2，P0 无审计逻辑，直接写"接线"会越界 | 明确"仅预留调用点，本版不实现逻辑"，并禁止预留点引入网络调用 |
| 5 | P0-9 registry 依赖 | ROADMAP 1.3 把 is_readonly 改为由 registry.writable 推导，但 registry 是 P1；P0 若照抄会依赖未交付模块 | FR-09 明确 P0 用现有 source/路径前缀，注释标注 P1 迁移 |
| 6 | P0-7 与 P1-8 | 版本号单一来源落地时 `sidebar` 反向 import 会自然消失；ROADMAP 把该修正列在 P1-8 | FR-07 前移消除，并在 0.3/第 8 节声明不降低 P1-8 其余要求 |
| 7 | 版本与 UA | ROADMAP 要求 UA 引用单一来源，但 UA 随两个文件删除已消解 | FR-07 明确"不再保留 UA，不为对齐复活死代码" |
| 8 | 更新日志处理 | ROADMAP 说"删更新日志对应项"，直接删等于篡改历史 | FR-06 改为整体迁入 CHANGELOG.md 并追加能力移除说明 |
| 9 | 验收可测性 | 初稿验收含"文档对齐"类主观表述 | 第 1 节成功标准全部量化，FR 逐条给机械验收 |
| 10 | 0.2 逐条核对 | 需证明"不降低标准"而非口头声明 | 新增 0.3 不降级对照表，逐条标明 P0 承担 / 保留至 P1 |

### 轮 2：源码事实核对与精度

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 11 | 市场键数量 | ROADMAP 称"12 个 i18n 市场键"，源码实为 6 键 × 中英双语 = 12 处 | FR-03 精确列出 6 键并注明双语 12 处 |
| 12 | 下载键清单 | ROADMAP 未给数量，易漏删 | FR-03 列全 12 键 × 双语 = 24 处 |
| 13 | i18n 幽灵键 | `download_dialog.py` 调用 5 个 i18n 未定义键（缺失时 `t()` 原样返回键名，用户看到英文键名），此前讨论与 ROADMAP 均未记载 | FR-03 显式记录为"随对话框删除而消解，无需修复"，避免误判遗漏 |
| 14 | `btn_refresh` | 该键存在但 P0 无刷新按钮，易被当孤儿键误删（P1-9 需要） | FR-03 明确保留 |
| 15 | 依赖包名与版本真实性 | 起草时误写包名；锁定的版本号未经核实可能不存在 | FR-02 更正为 `customtkinter==6.0.0`、`PyYAML==6.0.2`，并核实 PyPI 存在；注明最新 6.0.5 的升级路径 |
| 16 | 主题常量 | 原型尺寸若凭猜测会与产品不符 | 按 `theme.py` 真实值 1100×700 / 侧栏 200 / 详情 340 写入 5.1 |
| 17 | 未使用定义 | ROADMAP 0.2 只提"清除未使用定义"，未列全 | FR-03 列全 5 项并说明 `save/remove_custom_source` 的重新引入条件 |
| 18 | CI 触发 | ROADMAP 只给流水线顺序，未区分 tag 与 PR 触发 | FR-08 增加 tag 触发 release、PR 触发 ci.yml |
| 19 | 原型越界风险 | 原型若画出 harness 标注或能力域分类，等于宣称 P0 已实现 | 5.4 验证口径 + 虚线预留位标注"P1 交付，本版未启用" |
| 20 | 非 UI 需求可见性 | P0 大半是工程项，纯界面原型无法体现 | 5.3 交付态看板，把守门/CI/版本/文档核对原型化 |

### 轮 3：完整性、一致性与终检

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 21 | 讨论 A–E 覆盖 | 需逐类证明未遗漏 | 第 7 节验收矩阵增加 A–E 五行 |
| 22 | Never 清单核对 | 0.4 六条需逐条有落点 | 第 7 节增加 Never 逐条核对行 |
| 23 | 文件级清单 | 需求若只写动作不写路径，实施易漏 | 新增第 6 节交付物清单（删除/修改/新增/迁入） |
| 24 | 删除可恢复的磁盘风险 | 只写备份不写清理会无限增长 | 第 8 节增加 `trash_manifest.json` + 30 天清理，清理前可恢复 |
| 25 | 术语一致性 | 文档里 `category` 在 v1/v2 语义不同 | 0.4 明确本版沿用 v1 来源维度、P1 才重命名 |
| 26 | 交付物自洽 | PRD 与原型需口径一致（顶栏无按钮、只读态、删除文案、预留位） | 5.1/5.2 与原型实现逐项对齐，终检机械核对 |
| 27 | 版本号决策 | ROADMAP 未指定 P0 版本号 | 文档信息表定 v2.0.0 并给理由与替代方案的约束 |
| 28 | 迭代留痕 | 需可验证"至少 3 轮"与"直至达标" | 本节 3 轮共 28 项 + 第 10 节终检判定 |

### 轮 4：终检补漏（机械核对后）

| # | 检查项 | 发现 | 修正 |
|---|---|---|---|
| 29 | 原型数据自洽 | 侧栏统计写死 118，而原型示例仅 10 条，与计数、筛选按钮数量、卡片数互相冲突 | `sideStat` 动态取 `SKILLS.length`；PRD 5.1 统一为"当前显示 / 总数"同源口径 |
| 30 | 原型标注性质 | 顶栏"无技能获取入口（C1）"、P1 预留位标签属设计稿标注，可能被误读为产品 UI 元素 | 明确为原型标注，产品界面不出现；不改变"无下载/市场/刷新入口"的结论 |
| 31 | 检查规则校准 | 首轮机械核对 3 项 FAIL 均源于检查脚本规则过宽（把说明文字当按钮、`<li>` 前缀匹配、尾随换行），非交付物缺陷 | 校准规则后复检；交付物仅按第 29/30 项实际修订，不因误报降低要求 |

### 终检判定

- **相比讨论**：A–E 五类弱点逐条有落点或显式"保留要求至 P1"，无遗漏。
- **相比 ROADMAP**：P0-1~10 全覆盖；0.1/0.2/0.4 逐条核对；1 处精度修正（市场键）、1 处前移（依赖方向）、1 处历史处理策略（CHANGELOG）均已记录且未降低要求。
- **范围纪律**：无 P1–P3 功能被提前实现；无 0.4 Never 条目被违反。
- **标准水平**：4 轮共 31 项自检修正，全部为提高精度或补齐遗漏，无一项以放宽要求收敛范围。
- 结论：**通过**，可交付。

---

## 10. 终检判定

PRD 与原型共同满足：范围严格等于 P0、三条硬约束与不降级条款全部核对、验收可机械执行、迭代 4 轮（≥3）且无未关闭发现。**交付**。
