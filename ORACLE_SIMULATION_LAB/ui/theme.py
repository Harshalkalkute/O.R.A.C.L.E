"""OBSIDIAN CORE design tokens and widget factories."""
from __future__ import annotations

import customtkinter as ctk

from ui.colors import ACCENTS, C, set_accent  # noqa: F401


MONO = "Consolas"
SANS = "Segoe UI"
_fonts: dict = {}


def font(size: int = 13, weight: str = "normal", mono: bool = False) -> ctk.CTkFont:
    key = (size, weight, mono)
    if key not in _fonts:
        _fonts[key] = ctk.CTkFont(family=MONO if mono else SANS, size=size, weight=weight)
    return _fonts[key]


def usage_color(percent) -> str:
    if percent is None:
        return C.BORDER_HI
    return C.ACCENT if percent < 70 else C.WARN if percent < 90 else C.DANGER


def card(parent, **kw) -> ctk.CTkFrame:
    opts = dict(fg_color=C.PANEL, border_width=1, border_color=C.BORDER, corner_radius=4)
    opts.update(kw)
    return ctk.CTkFrame(parent, **opts)


def label(parent, text="", size=13, weight="normal", mono=False, muted=False, color=None, **kw) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text=text, font=font(size, weight, mono),
                        text_color=color or (C.SUBTEXT if muted else C.TEXT), **kw)


def section_header(parent, text: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text="▌ " + text.upper(), font=font(11, "bold", True), text_color=C.ACCENT, anchor="w")


def page_title(parent, title: str, subtitle: str = "") -> ctk.CTkFrame:
    f = ctk.CTkFrame(parent, fg_color="transparent")
    label(f, title, 24, "bold", anchor="w").pack(anchor="w")
    if subtitle:
        label(f, subtitle, 12, mono=True, muted=True, anchor="w").pack(anchor="w", pady=(2, 0))
    return f


def button(parent, text, command=None, primary=False, danger=False, width=0, height=32, **kw) -> ctk.CTkButton:
    if primary:
        opts = dict(fg_color=C.ACCENT, hover_color=C.ACCENT_HOVER, text_color=C.BG, border_width=0)
    elif danger:
        opts = dict(fg_color="transparent", hover_color="#2A1414", text_color=C.DANGER, border_width=1, border_color="#5A2A2A")
    else:
        opts = dict(fg_color="transparent", hover_color=C.PANEL_HI, text_color=C.TEXT, border_width=1, border_color=C.BORDER_HI)
    opts.update(kw)
    if width:
        opts["width"] = width
    opts.setdefault("font", font(12, "bold" if primary else "normal"))
    return ctk.CTkButton(parent, text=text, command=command, height=height, corner_radius=4, **opts)


def entry(parent, placeholder="", mono=False, **kw) -> ctk.CTkEntry:
    opts = dict(fg_color=C.BG, border_color=C.BORDER_HI, border_width=1, text_color=C.TEXT,
                placeholder_text_color=C.SUBTEXT, corner_radius=4, height=34, font=font(13, mono=mono))
    opts.update(kw)
    return ctk.CTkEntry(parent, placeholder_text=placeholder, **opts)


def progress(parent, height: int = 8) -> ctk.CTkProgressBar:
    bar = ctk.CTkProgressBar(parent, height=height, corner_radius=2, fg_color=C.BORDER, progress_color=C.ACCENT)
    bar.set(0)
    return bar


def option_menu(parent, values, command=None, variable=None, width=160) -> ctk.CTkOptionMenu:
    return ctk.CTkOptionMenu(parent, values=values, command=command, variable=variable, width=width, height=32,
                             corner_radius=4, fg_color=C.BG, button_color=C.PANEL_HI, button_hover_color=C.BORDER_HI,
                             text_color=C.TEXT, dropdown_fg_color=C.PANEL, dropdown_text_color=C.TEXT,
                             dropdown_hover_color=C.PANEL_HI, font=font(12))


def switch(parent, text, variable=None, command=None) -> ctk.CTkSwitch:
    return ctk.CTkSwitch(parent, text=text, variable=variable, command=command, font=font(12), text_color=C.TEXT,
                         progress_color=C.ACCENT, button_color=C.TEXT, button_hover_color=C.TEXT, fg_color=C.BORDER_HI)


def checkbox(parent, text, variable=None, command=None) -> ctk.CTkCheckBox:
    return ctk.CTkCheckBox(parent, text=text, variable=variable, command=command, font=font(13), text_color=C.TEXT,
                           fg_color=C.ACCENT, hover_color=C.ACCENT_HOVER, border_color=C.BORDER_HI,
                           checkmark_color=C.BG, corner_radius=3, border_width=2)


def scroll_frame(parent, **kw) -> ctk.CTkScrollableFrame:
    opts = dict(fg_color="transparent", scrollbar_button_color=C.BORDER_HI, scrollbar_button_hover_color=C.MUTED)
    opts.update(kw)
    return ctk.CTkScrollableFrame(parent, **opts)
