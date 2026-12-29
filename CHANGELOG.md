# 更新日志

本文件记录 Skill Manager 的版本变更。v1.x 历史由 README 第 13 章整体迁移，史实未改动；其中提到的下载/技能市场能力已于 v2.0.0 永久移除（见 `docs/adr/0001-no-remote-skill-fetch.md`）。

## v2.1.0（P1 归属与分类）

- 每个技能标明注册在哪个工具、能被谁调用、怎么调用（调用方式由 registry 生成，可一键复制；不伪造斜杠命令），无法判定显式显示「未识别」
- 能力分类（11 类含未分类）：用户手动修正最高优先且重扫不回退，修正存入 `~/.skill_manager/overrides.json`，不写技能目录
- 侧栏三维筛选（归属 × 能力分类 × 可用工具）+ 技能库大数字统计；卡片显示工具/分类徽章与归属·版本·大小页脚；详情主区只放决策信息，技术信息默认折叠
- 同名技能注册在多处时全部保留并标注「多处注册」；CI 升级为 ubuntu+windows 双平台

## v2.0.0（P0 交付基线）

**定位转变**：由「本地技能浏览器 + URL 下载器」转为纯本地 Skill 治理控制台。技能从何而来不由本工具回答；本工具负责发现、查看、同步与可恢复地移除已存在于本机的技能。

### 移除（破坏性变更）

- 移除直接从 GitHub / .zip 下载技能的能力，永不恢复（硬约束 C1、ADR 0001）；删除下载对话框、下载器、技能市场死代码与全部相关 i18n 键，顶栏不再有下载/市场入口
- 依赖树移除网络客户端库 `requests`；`requirements.txt` 改为锁定版本

### 新增

- CI 守门 `scripts/check_no_fetch.py`：网络库导入、下载符号、ZipFile、下载/市场 i18n 键或网络依赖一旦回潮即 CI 失败
- 可恢复删除：「移至回收站」把技能移入 `~/.skill_manager/trash/` 并写入 `trash_manifest.json`，30 天后自动清理；内置/组合技能在 core 层强制只读，绕过 UI 也删不掉
- `LICENSE`（MIT）、本文件、版本单一来源 `_version.py`
- 发布流水线（tag 触发：守门 → 测试 → PyInstaller exe → Inno Setup 安装包 → GitHub Release 附 SHA256SUMS；产物未做代码签名，见 README 安装说明）

### 变更

- 界面改版为暖纸底、单一主色的工作台主题（UI-REVIEW v2 令牌）：来源色 15 个归并为 5 个语义色族，分类徽章中性化，侧栏 224px、详情 348px，详情按钮改为「打开目录（主）/ 同步（描边）/ 移至回收站（危险浅底）」层级
- 同步增加路径安全校验（源目录、技能名、目标包含关系）；修复同步目标前缀误判与侧栏三个幽灵 i18n 键

## v1.0.0 (2026-07-09)

**初始版本**

- 自动扫描 5 个来源目录的本地技能
- 卡片式技能展示，支持点击查看详情
- 实时搜索过滤功能
- 按来源筛选（内置/组合/Claude/Agent/用户）
- 技能删除功能（内置技能只读保护）
- 从 GitHub URL / .zip 链接下载安装技能
- 内置社区技能市场
- 科技风深色主题 UI
- 中英文多语言支持
- HTTPS 安全下载 + 路径穿越防护
- PyInstaller 单文件 .exe 打包
- Inno Setup 安装程序（含控制面板卸载）

## v1.1.0 (2026-07-09)

**分类优化 + 性能提升 + 中文描述 + 文字增强**

**新增功能**：
- 技能分类简化：「跨平台」「平台专属」「用户安装」三级分类替代原来的 5 种来源筛选
- 中文描述翻译：内置 60+ 常见技能的中文描述映射，卡片优先显示中文
- 技能同步：支持将用户技能一键同步到 Claude/Agent/User 平台目录
- 详情面板双语：同时显示中文和英文描述

**性能优化**：
- 卡片渲染优化：跳过未变化的列表重绘
- 文字可读性提升：字号增大、颜色提亮、全局加粗

**UI 改进**：
- 文字亮度提升：`text_primary` 从 `#e2e8f0` → `#f1f5f9`，`text_secondary` 从 `#94a3b8` → `#cbd5e1`
- 字号增大：标题 16pt、正文 11pt、卡片名 14pt bold
- 新增分类标签（绿色=跨平台、金色=平台专属、蓝色=用户安装）
- 来源图例缩小为信息性展示

**Bug 修复**：
- 修复 `Sidebar.__init__` 过早触发回调导致 `_marketplace` 未定义的崩溃
- 修复 `SourceBadge` 使用 8 位 hex 颜色导致 tkinter 报错
- 修复 `pack`/`grid` 混用导致的布局冲突
- 修复 `os.makedirs(prefix_len=0)` 无效参数
- 修复 `ALLOWED_SCHEMES` 使用 `https://` 导致所有 HTTPS 被拒绝
- 修复 `marketplace_panel` 空集判断逻辑
- 清理未使用的 `subprocess` 导入

## v1.2.0 (2026-07-09)

**质量审计修复 + 日志系统 + 代码规范化**

**P0 修复**：
- 统一版本号为 1.2.0（app.py / installer.iss / README 三处同步）
- 生成 `assets/icons/icon.ico` 占位图标，Inno Setup 安装包可正常编译

**P1 修复**：
- 所有 `except Exception: pass` 改为记录日志（`utils/logger.py` 新增）
- `_CN_MAP` 子串匹配改为精确匹配 + 词边界正则，避免误匹配
- 清理 filter 逻辑，移除 v1.0 source filter 残留代码
- 新增 `.gitignore`（忽略 `__pycache__/`、`build/`、`dist/`、`.env` 等）
- `downloader.py` 和 `marketplace.py` 的 `requests.get` 添加 `User-Agent` 头

**代码质量**：
- 新增 `utils/logger.py` 日志模块，日志写入 `~/.skill_manager/logs/`
- 异常不再静默吞噬，均有日志记录
- 更新版本日志

## v1.3.0 (2026-07-16)

**重大安全加固 + 技能商店国内镜像 + 全平台扫描 + 动态图例**

**安全加固（核心）**：
- **Zip Slip 防护**：`downloader.py` 重写解压逻辑，使用 `os.path.realpath()` 前缀校验，彻底杜绝路径穿越攻击
- **Zip Bomb 检测**：解压前预计算压缩包总解压大小，超过 500MB 自动拒绝，防止磁盘耗尽攻击
- **流式下载**：`downloader.py` 改为 `tempfile.mkstemp()` + `requests.iter_content()` 流式写入磁盘，不再将整个 zip 加载到内存
- **原子同步**：`manager.py` 技能同步改为先复制到 `.tmp` 临时目录，再用 `os.replace()` 原子替换，避免中断导致数据损坏
- **可取消下载**：`download_dialog.py` 使用 `threading.Event` 实现真正可中断的下载线程
- **错误信息脱敏**：`_log_safe_error()` 过滤日志中的敏感路径信息

**技能商店（国内可用）**：
- **三源回退策略**：`marketplace.py` 实现 GitHub 原站 → `ghfast.top` 国内镜像 → 本地 JSON 缓存三级回退
- **指数退避重试**：连接失败时自动重试，退避基数 1.5 倍
- **缓存管理**：成功获取的数据自动缓存到本地，下次启动无网络也能显示历史列表
- **Schema 校验**：市场 JSON 数据格式校验，防止畸形数据导致崩溃
- **缓存状态显示**：`marketplace_panel.py` 显示「正在使用缓存数据」提示

**全平台技能扫描**：
- **15+ 平台预设**：`paths.py` 新增 OpenAI Codex、Cursor、Trae、Windsurf、Continue、Aider、MCP、GitHub Copilot、Cline 等平台路径
- **全局递归搜索**：在 `~` 目录下递归搜索所有 `SKILL.md`（最大深度 4 层），发现未知平台的技能
- **用户自定义路径**：支持通过 `~/.skill_manager/config.json` 添加自定义扫描目录
- **智能分类**：递归发现的技能统一标记为 `discovered` 来源，与预设平台区分

**UI 优化**：
- **动态侧边栏图例**：`sidebar.py` 的 `update_stats()` 仅显示当前电脑实际存在的来源，未安装的平台不显示颜色和标注，避免视觉干扰
- **搜索防抖**：`app.py` 搜索输入增加 300ms 防抖，避免频繁重绘导致卡顿
- **新增平台配色**：`theme.py` 为 10 个新平台添加专属颜色（Codex 紫、Cursor 青、Trae 蓝等）

**工程规范**：
- **版本封装**：`__version__ = "1.3.0"` 统一集中在 `app.py`，所有模块通过导入引用
- **严格层级结构**：docstring → imports → constants → internal functions → public API
- **模块依赖单向化**：ui → core → utils，禁止反向依赖
- **日志自动清理**：`logger.py` 新增 `_cleanup_old_logs()`，自动删除 30 天前的日志文件
- **跨平台目录打开**：`manager.py` 的 `open_skill_dir()` 支持 Windows (`os.startfile`) / macOS (`open`) / Linux (`xdg-open`)
- **i18n 完整覆盖**：`i18n.py` 新增所有新平台的中英文翻译

**Bug 修复**：
- 修复 `marketplace.py` 默认仓库 `AstraBert/micode-skills` 不存在导致的 404 问题（通过回退机制兼容）
- 修复 `scanner.py` 对未知来源技能返回空字符串 `source=""` 的问题
- 修复 `sidebar.py` 图例固定渲染所有平台导致的信息密度过高问题

## v1.4.0 (2026-07-16)

**技能去重 + 市场容错 + 响应式布局 + 错误透明化**

**技能扫描去重（核心修复）**：
- **版本去重**：`paths.py` 新增 `_deduplicate_by_version()` 函数，当同一技能出现在多个版本目录时（如 `builtin_skills/0.1.3/` 和 `0.1.5/`），自动保留最新版本，消除重复条目
- **版本提取**：`_extract_version_from_path()` 从路径中提取语义版本号进行比较
- **稳定排序**：去重后按来源和名称排序，确保技能列表顺序一致
- **扫描日志**：`find_skill_dirs()` 完成后记录找到的技能总数和去重数量

**技能市场容错（核心修复）**：
- **多源尝试**：`marketplace.py` 从单个仓库改为多仓库列表尝试（main 分支 + master 分支）
- **内置兜底列表**：网络不可用时返回内置技能列表（Claude Code、MiMoCode、社区精选），用户始终能看到可安装的技能
- **四层回退**：GitHub 原站 → ghfast.top 镜像 → 本地缓存 → 内置列表，确保永远不返回空
- **详细错误返回**：`fetch_marketplace()` 返回值新增 `errors` 列表，包含每个失败源的具体错误原因（超时/404/连接失败）

**错误透明化（核心修复）**：
- **错误详情展示**：`marketplace_panel.py` 新增 `_error_detail` 标签，在市场面板中显示每个失败源的具体错误
- **降级提示**：使用内置列表时显示黄色警告「⚠ 使用内置技能列表（网络不可用）」
- **安装错误**：安装失败时显示具体错误信息而非通用提示

**响应式卡片布局（核心修复）**：
- **窗口缩放自适应**：`ScrollableCardGrid` 绑定 `<Configure>` 事件，窗口大小变化时自动重排列数
- **防抖重排**：150ms 防抖避免频繁重排，性能更优
- **最小 2 列保证**：`_calc_columns()` 确保至少 2 列，避免初始渲染只有 1 列的问题
- **自适应文字换行**：`SkillCard.update_wraplength()` 根据列宽动态调整文字换行长度
- **延迟布局**：初始渲染时若几何信息未就绪，200ms 后自动重排
- **描述截断优化**：卡片描述截断长度从 80 提升到 100 字符

**版本封装**：
- `__version__` 统一更新为 `"1.4.0"`
- `USER_AGENT` 在 `downloader.py` 和 `marketplace.py` 中同步更新为 `"SkillManager/1.4.0"`
- V1.3 代码完整保留在独立文件夹 `Skill_Manager_V1.3/`，实现版本隔离

## v1.4.1 (2026-07-16)

**移除技能市场 + 恢复 V1.2 卡片布局 + 保留全部安全加固**

**功能精简（核心变更）**：
- **移除技能市场**：删除顶部的「技能市场」按钮和整个市场浏览面板。GitHub 不仅包含技能，还包含程序和工具，不适合作为定向技能源。保留 URL 下载功能，用户可通过提供 GitHub 链接直接下载技能
- **简化 app.py**：移除 `_toggle_marketplace()`、`_on_marketplace_install()`、`_marketplace_visible` 等市场相关逻辑，恢复 V1.2 的简洁三栏布局（侧边栏 + 卡片网格 + 详情面板）

**卡片布局恢复（核心修复）**：
- **恢复 V1.2 原始卡片样式**：`components.py` 回退到 V1.2 版本，移除 V1.4 引入的响应式重排逻辑（`<Configure>` 绑定、防抖重排、动态 wraplength），恢复固定的 `wraplength=220` 和简洁的 `ScrollableCardGrid`
- **恢复 V1.2 侧边栏**：`sidebar.py` 回退到 V1.2 版本，移除动态图例逻辑，恢复固定显示所有来源的图例
- **恢复 V1.2 下载对话框**：`download_dialog.py` 回退到 V1.2 版本的简洁布局，保留 V1.3 的 `threading.Event` 可取消下载功能

**保留的安全加固（未变动）**：
- Zip Slip 路径穿越防护（`downloader.py._safe_extract()`）
- Zip Bomb 解压大小检测（`downloader.py._check_zip_bomb()`）
- 流式下载到临时文件（`downloader.py._download_to_file()`）
- 原子同步（`manager.py` 临时目录 + `os.replace()`）
- 技能去重（`paths.py._deduplicate_by_version()`）
- 三层扫描策略（`paths.py` 预设 + 递归 + 自定义路径）
- 搜索防抖 300ms（`app.py._on_search()`）
