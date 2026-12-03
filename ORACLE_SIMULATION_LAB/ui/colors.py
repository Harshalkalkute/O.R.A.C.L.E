"""OBSIDIAN CORE colour tokens (pure Python, no GUI imports)."""

ACCENTS = {"Electric Lime": "#B7FF3C", "Muted Green": "#6F9F48"}


class C:
    BG = "#080B0A"          # obsidian black
    PANEL = "#101513"       # deep charcoal
    PANEL_HI = "#16201B"
    BORDER = "#1F2A25"
    BORDER_HI = "#34463C"
    ACCENT = "#B7FF3C"      # electric lime
    ACCENT_HOVER = "#9AD92F"
    MUTED = "#6F9F48"       # muted green
    TEXT = "#E8EEE8"        # soft white
    SUBTEXT = "#89958C"     # secondary text
    DANGER = "#FF6B6B"
    WARN = "#FFC857"


def set_accent(name: str) -> None:
    C.ACCENT = ACCENTS.get(name, ACCENTS["Electric Lime"])
    C.ACCENT_HOVER = "#9AD92F" if C.ACCENT == "#B7FF3C" else "#5B8639"
