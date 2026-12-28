"""System language detection and UI string translations."""

import ctypes
import locale
from utils.logger import get_logger

_log = get_logger("i18n")


def _detect_lang() -> str:
    """Detect system UI language."""
    try:
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
        # 0x04 = zh (Chinese), 0x09 = en (English)
        if lang_id == 0x04:
            return "zh"
    except Exception as e:
        _log.debug("Cannot detect language via WinAPI: %s", e)
    try:
        loc = locale.getdefaultlocale()[0] or ""
        if loc.startswith("zh"):
            return "zh"
    except Exception as e:
        _log.debug("Cannot detect language via locale: %s", e)
    return "en"


LANG = _detect_lang()

STRINGS = {
    "zh": {
        "app_title": "Skill Manager - MiMoCode 技能管理器",
        "search_placeholder": "搜索技能...",
        "all": "全部",
        "builtin": "内置",
        "compose": "组合",
        "claude": "Claude",
        "agent": "Agent",
        "user": "用户",
        "codex": "Codex",
        "trae": "Trae",
        "cursor": "Cursor",
        "windsurf": "Windsurf",
        "continue": "Continue",
        "aider": "Aider",
        "mcp": "MCP",
        "github_copilot": "Copilot",
        "cline": "Cline",
        "discovered": "已发现",
        "stats_total": "总计",
        "btn_delete": "移至回收站",
        "btn_open_dir": "打开目录",
        "detail_name": "名称",
        "detail_source": "来源",
        "detail_path": "路径",
        "detail_desc": "描述",
        "detail_version": "版本",
        "detail_files": "文件",
        "detail_size": "大小",
        "detail_readonly": "内置技能，不可删除",
        "app_subtitle": "MiMoCode 技能管理",
        "filter_label": "来源筛选",
        "stats_label": "统计",
        "btn_refresh": "刷新",
        "delete_confirm": "移至回收站？",
        "delete_msg": "确定要将技能 \"{name}\" 移至回收站吗？\n\n路径: {path}\n\n技能会移入 Skill Manager 备份区（~/.skill_manager/trash），可手动恢复，30 天后自动清理。",
        "delete_success": "已移至回收站，可随时恢复",
        "delete_fail": "移至回收站失败",
        "no_skills": "没有找到技能",
        "files_count": "{n} 个文件/目录",
        "source_legend": "来源标识",
        "shared": "共用",
        "bundled": "自带",
        "installed": "我安装的",
        "unknown": "未识别",
        "filter_shared": "共用",
        "filter_bundled": "自带",
        "filter_installed": "我安装的",
        "filter_unknown": "未识别",
        "detail_cn_desc": "中文描述",
        "detail_en_desc": "英文描述",
        "btn_sync": "同步到其他平台",
        "sync_title": "同步技能",
        "sync_msg": "将技能 \"{name}\" 同步到以下平台：",
        "sync_success": "同步完成",
        "sync_fail": "同步失败",
    },
    "en": {
        "app_title": "Skill Manager - MiMoCode Skill Manager",
        "search_placeholder": "Search skills...",
        "all": "All",
        "builtin": "Built-in",
        "compose": "Compose",
        "claude": "Claude",
        "agent": "Agent",
        "user": "User",
        "codex": "Codex",
        "trae": "Trae",
        "cursor": "Cursor",
        "windsurf": "Windsurf",
        "continue": "Continue",
        "aider": "Aider",
        "mcp": "MCP",
        "github_copilot": "Copilot",
        "cline": "Cline",
        "discovered": "Discovered",
        "stats_total": "Total",
        "btn_delete": "Move to Trash",
        "btn_open_dir": "Open Folder",
        "detail_name": "Name",
        "detail_source": "Source",
        "detail_path": "Path",
        "detail_desc": "Description",
        "detail_version": "Version",
        "detail_files": "Files",
        "detail_size": "Size",
        "detail_readonly": "Built-in skill, cannot be deleted",
        "app_subtitle": "MiMoCode Skill Manager",
        "filter_label": "Source Filter",
        "stats_label": "Statistics",
        "btn_refresh": "Refresh",
        "delete_confirm": "Move to Trash?",
        "delete_msg": 'Move skill "{name}" to trash?\n\nPath: {path}\n\nIt will be moved to the Skill Manager backup area (~/.skill_manager/trash), can be restored manually, and is cleaned up after 30 days.',
        "delete_success": "Moved to trash, can be restored",
        "delete_fail": "Failed to move to trash",
        "no_skills": "No skills found",
        "files_count": "{n} files/dirs",
        "source_legend": "Source Legend",
        "shared": "Shared",
        "bundled": "Bundled",
        "unknown": "Unknown",
        "installed": "Installed",
        "filter_shared": "Shared",
        "filter_bundled": "Bundled",
        "filter_unknown": "Unknown",
        "filter_installed": "Installed",
        "detail_cn_desc": "Chinese Desc",
        "detail_en_desc": "English Desc",
        "btn_sync": "Sync to Other Platforms",
        "sync_title": "Sync Skill",
        "sync_msg": 'Sync skill "{name}" to:',
        "sync_success": "Sync complete",
        "sync_fail": "Sync failed",
    },
}


def t(key: str, **kwargs) -> str:
    """Translate a key using the detected language."""
    s = STRINGS.get(LANG, STRINGS["en"]).get(key, key)
    if kwargs:
        return s.format(**kwargs)
    return s
