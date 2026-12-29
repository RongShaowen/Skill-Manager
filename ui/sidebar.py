"""Left sidebar: library total + origin/category/harness filters.

Dual-dimension filtering (P1-7): origin scope, capability
category and callable harness combine with AND.
"""

import customtkinter as ctk
from ui.theme import COLORS, FONT_BODY, FONT_SMALL, SIDEBAR_W
from utils.i18n import t

ORIGIN_ORDER = ("shared", "bundled", "installed", "unknown")
CATEGORY_ORDER = (
    "doc_writing", "presentation", "spreadsheet", "code_engineering",
    "design_frontend", "research", "collab_office", "media_content",
    "security_audit", "ops_runtime", "unclassified",
)


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_filter=None, **kw):
        kw.setdefault("fg_color", COLORS["bg_sidebar"])
        kw.setdefault("corner_radius", 0)
        kw.setdefault("width", SIDEBAR_W)
        super().__init__(master, **kw)
        self.pack_propagate(False)
        self._on_filter = on_filter
        self._selected = {"origin": "all", "category": "all",
                          "harness": "all"}
        self._buttons = {"origin": {}, "category": {}, "harness": {}}

        ctk.CTkLabel(
            self, text="Skill Manager", font=("Segoe UI", 16, "bold"),
            text_color=COLORS["text_primary"],
        ).pack(pady=(20, 2), padx=16, anchor="w")
        from _version import __version__
        ctk.CTkLabel(
            self, text=f"v{__version__}", font=FONT_SMALL,
            text_color=COLORS["text_dim"],
        ).pack(padx=16, anchor="w")
        ctk.CTkLabel(
            self, text=t("library"), font=FONT_SMALL,
            text_color=COLORS["text_dim"],
        ).pack(padx=16, pady=(18, 0), anchor="w")
        self._total_label = ctk.CTkLabel(
            self, text="–", font=("Segoe UI", 30, "bold"),
            text_color=COLORS["text_primary"],
        )
        self._total_label.pack(padx=16, anchor="w")

        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent",
            scrollbar_button_color=COLORS["scrollbar"],
            scrollbar_button_hover_color=COLORS["scrollbar_hover"],
        )
        self._scroll.pack(fill="both", expand=True, padx=4, pady=(8, 12))
        self._sections = {}
        for dimension, title_key in (
                ("origin", "filter_origin"),
                ("category", "filter_category"),
                ("harness", "filter_harness")):
            ctk.CTkLabel(
                self._scroll, text=t(title_key), font=FONT_SMALL,
                text_color=COLORS["text_dim"],
            ).pack(padx=12, pady=(12, 4), anchor="w")
            frame = ctk.CTkFrame(self._scroll, fg_color="transparent")
            frame.pack(fill="x", padx=8)
            self._sections[dimension] = frame

    def _make_btn(self, dimension, key, label, count):
        btn = ctk.CTkButton(
            self._sections[dimension],
            text=f"{label}   {count}", font=FONT_BODY,
            fg_color="transparent", hover_color=COLORS["bg_card_hover"],
            text_color=COLORS["text_secondary"], border_width=0,
            height=34, corner_radius=10, anchor="w",
            command=lambda d=dimension, k=key: self._activate(d, k),
        )
        btn.pack(fill="x", pady=1)
        self._buttons[dimension][key] = btn

    def _activate(self, dimension, key):
        self._selected[dimension] = key
        self._paint()
        if self._on_filter:
            self._on_filter(dict(self._selected))

    def _paint(self):
        for dimension, buttons in self._buttons.items():
            for key, btn in buttons.items():
                if self._selected[dimension] == key:
                    btn.configure(fg_color=COLORS["primary_soft"],
                                  text_color=COLORS["primary"])
                else:
                    btn.configure(fg_color="transparent",
                                  text_color=COLORS["text_secondary"])

    def clear_filters(self):
        self._selected = {"origin": "all", "category": "all",
                          "harness": "all"}
        self._paint()
        if self._on_filter:
            self._on_filter(dict(self._selected))

    def update_stats(self, total, origin_counts, category_counts,
                     harness_counts):
        self._total_label.configure(text=str(total))
        for dimension in self._buttons:
            for btn in self._buttons[dimension].values():
                btn.destroy()
            self._buttons[dimension].clear()
        self._make_btn("origin", "all", t("all"), total)
        for origin in ORIGIN_ORDER:
            if origin_counts.get(origin):
                self._make_btn("origin", origin, t(origin),
                               origin_counts[origin])
        self._make_btn("category", "all", t("all"), total)
        for category in CATEGORY_ORDER:
            if category_counts.get(category):
                self._make_btn("category", category,
                               t(f"category.{category}"),
                               category_counts[category])
        self._make_btn("harness", "all", t("all"), total)
        for harness_id in sorted(harness_counts):
            self._make_btn("harness", harness_id,
                           t(f"harness.{harness_id}"),
                           harness_counts[harness_id])
        for dimension in self._selected:
            if self._selected[dimension] not in self._buttons[dimension]:
                self._selected[dimension] = "all"
        self._paint()
