"""Workbench theme: warm paper surfaces, one primary color.

Tokens implement docs/redesign/UI-REVIEW.md section 6 (v2 visual
redesign). Contrast ratios there were computed for these exact
values; do not tweak a hex without re-checking contrast.

Tk font sizes are points, not CSS px: values below target the
rendered sizes in UI-REVIEW.md 6.2 (body ~14px, card title ~16px,
badge ~12px) at standard Windows scaling.
"""

# ── Color tokens ─────────────────────────────────────────────
COLORS = {
    # Surfaces
    "bg_dark":       "#F5F2EB",  # paper: main content area
    "bg_panel":      "#F5F2EB",  # center column sits on paper
    "bg_sidebar":    "#FBF9F5",  # panel: sidebar
    "bg_card":       "#FFFFFF",
    "bg_card_hover": "#FAF8F2",
    "bg_input":      "#FFFFFF",
    # Ink (text) — 17.16 / 7.37 / 5.65 on white
    "text_primary":   "#1E1B16",
    "text_secondary": "#5C5549",
    "text_dim":       "#6F6657",
    # Lines
    "border":       "#E6E0D4",  # decorative hairline
    "border_light": "#C9C0AF",  # control secondary border
    "field":        "#948A75",  # input boundary (>=3:1)
    # Single interactive accent
    "primary":       "#2B59C3",
    "primary_hover": "#2349A6",
    "primary_soft":  "#EBF0FC",
    "on_primary":    "#FFFFFF",
    # Semantic
    "danger":       "#B3402F",
    "danger_hover": "#9C3626",
    "danger_soft":  "#FBEDEA",
    "success":      "#1F7A52",
    "success_soft": "#E6F4EC",
    # Neutral badge (category)
    "badge_bg":   "#F5F2EA",
    "badge_text": "#5C5549",
    # Scrollbar
    "scrollbar":       "#D5CCBB",
    "scrollbar_hover": "#C9C0AF",
}

# ── Source colors: 5 semantic families, deep text on soft tint ──
# (text, background) pairs, 5.28-6.22:1 per UI-REVIEW.md 6.1.
# Sources beyond the five families map to the closest family;
# P1 harness identity colors supersede this table (UI-REVIEW-v3).
_SOURCE_FAMILIES = {
    "amber":  ("#8A5A00", "#FBF1DC"),  # builtin
    "plum":   ("#6D3FA8", "#F3ECFA"),  # compose
    "teal":   ("#0B6B6E", "#E2F3F2"),  # claude-like
    "moss":   ("#2E6B3E", "#E7F3E9"),  # agent-like
    "indigo": ("#2B59C3", "#EBF0FC"),  # user-installed
    "neutral": ("#5C5549", "#F5F2EA"),  # discovered / unknown
}

SOURCE_BADGE_COLORS = {
    "builtin":        _SOURCE_FAMILIES["amber"],
    "compose":        _SOURCE_FAMILIES["plum"],
    "claude":         _SOURCE_FAMILIES["teal"],
    "agent":          _SOURCE_FAMILIES["moss"],
    "user":           _SOURCE_FAMILIES["indigo"],
    "codex":          _SOURCE_FAMILIES["moss"],
    "trae":           _SOURCE_FAMILIES["teal"],
    "cursor":         _SOURCE_FAMILIES["teal"],
    "windsurf":       _SOURCE_FAMILIES["teal"],
    "continue":       _SOURCE_FAMILIES["moss"],
    "aider":          _SOURCE_FAMILIES["moss"],
    "mcp":            _SOURCE_FAMILIES["neutral"],
    "github_copilot": _SOURCE_FAMILIES["moss"],
    "cline":          _SOURCE_FAMILIES["teal"],
    "discovered":     _SOURCE_FAMILIES["neutral"],
}

# Text-only view for legend dots and detail source label.
SOURCE_COLORS = {name: pair[0] for name, pair in SOURCE_BADGE_COLORS.items()}

# Category badges are neutral by design (not visual noise).
CATEGORY_COLORS = {
    "shared":         COLORS["badge_text"],
    "bundled":        COLORS["badge_text"],
    "unknown":        COLORS["badge_text"],
    "installed":      COLORS["badge_text"],
}

# ── Fonts ────────────────────────────────────────────────────
_UI_FONT = "Segoe UI"
FONT_TITLE     = (_UI_FONT, 15, "bold")   # detail title ~20px
FONT_HEADING   = (_UI_FONT, 12, "bold")
FONT_BODY      = (_UI_FONT, 11)           # ~14px
FONT_SMALL     = (_UI_FONT, 10)           # ~13px
FONT_CODE      = ("Cascadia Code", 9)     # paths/files only, ~12px
FONT_STAT      = (_UI_FONT, 11, "bold")
FONT_STAT_NUM  = (_UI_FONT, 24, "bold")
FONT_CARD_NAME = (_UI_FONT, 12, "bold")   # ~16px
FONT_CARD_DESC = (_UI_FONT, 11)           # ~14px
FONT_BADGE     = (_UI_FONT, 9, "bold")    # ~12px, not monospace

# ── Dimensions ───────────────────────────────────────────────
WINDOW_W = 1100
WINDOW_H = 700
SIDEBAR_W = 224
DETAIL_W = 348
CARD_PAD = 12
CARD_RADIUS = 14
BUTTON_RADIUS = 12
INPUT_RADIUS = 12
SCROLL_SPEED = 20
