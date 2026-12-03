"""Lengths in millimetres and inches everywhere (Ivan, 2026-12-03: «ovunque ci sia una misura metti mm e inch»).

FeedLab computes in millimetres. Every length shown to the user carries both units: the chosen one first
(the «Viti» / «Unità» choice: Pollici (UNC) → inch, Metriche (M) → mm) and the other one in brackets:

    imperial:  0.724 in (18.40 mm)        metric:  18.40 mm (0.724 in)

`dual(text)` rewrites every «N mm» of a text (also «Ø N mm», «±N mm», «a × b mm», «N–M mm», «da N a M mm»)
and is idempotent, so the interface proxy (i18n.wrap) can apply it to every label, caption, table cell, metric,
plotly hover text and matplotlib text without double conversions.
`dim(mm)` is the dimension text of the drawings (no unit name, the title block says which unit is first).
"""
from __future__ import annotations

import functools
import re

IN = 25.4
SYSTEMS = ("imperial", "metric")
_sys = "imperial"                      # UNC by default, as the waveguide flanges (Ivan, 2026-12-02)


def set_system(system: str | None) -> str:
    global _sys
    _sys = system if system in SYSTEMS else "imperial"
    return _sys


def get_system() -> str:
    return _sys


def inch_first(system: str | None = None) -> bool:
    return (system or _sys) == "imperial"


def _decimals(numstr: str) -> int:
    return len(numstr.split(".")[1]) if "." in numstr else 0


def _inch_str(mm: float, mm_decimals: int) -> str:
    """Inch value with one decimal more than the millimetres (≥ 3, ≤ 4): 18.40 mm → 0.724 in."""
    nd = min(4, max(3, mm_decimals + 1))
    if abs(mm) >= 254:                 # long lengths (dish diameters): fewer decimals
        nd = min(nd, 1 if abs(mm) >= 2540 else 2)
    return f"{mm / IN:.{nd}f}"


def fmt(mm: float, nd: int = 2, system: str | None = None) -> str:
    """«18.40 mm (0.724 in)» or «0.724 in (18.40 mm)»."""
    m = f"{mm:.{nd}f}"
    i = _inch_str(mm, nd)
    return f"{i} in ({m} mm)" if inch_first(system) else f"{m} mm ({i} in)"


def other(mm: float, nd: int = 2, system: str | None = None) -> str:
    """Only the converted value, for a length entered in mm: «0.724 in» (always inch: inputs are in mm)."""
    return f"{_inch_str(mm, nd)} in"


def dim(mm: float, nd: int = 2, system: str | None = None) -> str:
    """Dimension of a drawing: «18.40 [0.724]» (metric) or «0.724 [18.40]» (inch first)."""
    m = f"{mm:.{nd}f}"
    i = _inch_str(mm, nd)
    return f"{i} [{m}]" if inch_first(system) else f"{m} [{i}]"


def drawing_units_note(system: str | None = None) -> str:
    return "inch [mm]" if inch_first(system) else "mm [inch]"


# ------------------------------------------------------------------ texts
_NUM = r"\d+(?:\.\d+)?"
_PFX = r"(?:[Ø⌀□±]\s?)?"
_SEP = r"(?:\s?[×x÷–…]\s?|\s(?:a|to|e|and|-)\s|-)"
# «N mm» not already converted (not inside «… in (N mm)»), «mm» not followed by ², ³, / or a letter
_RX = re.compile(r"(?<![\w.,/])(?P<all>(?P<p1>" + _PFX + r")(?P<n1>[-−+]?" + _NUM + r")"
                 r"(?:(?P<sep>" + _SEP + r")(?P<p2>" + _PFX + r")(?P<n2>" + _NUM + r"))?)"
                 r"\s?mm(?![\w²³/])(?!\s?\(\s?[Ø⌀□±]?\s?[-−+]?" + _NUM + r"(?:\s?" + _SEP + r"[Ø⌀□±]?\s?" + _NUM + r")?(?:\s?in|\")\))")


def _f(s: str) -> float:
    return float(s.replace("−", "-"))


def _signed(n: str) -> str:
    v = _inch_str(_f(n), _decimals(n))
    if n[:1] == "+":
        return "+" + v
    return v.replace("-", "−") if n[:1] == "−" else v


def _sub(mo, system):
    st, en = mo.span()
    if mo.group(0).endswith(("0mm", "1mm", "2mm", "3mm", "4mm", "5mm", "6mm", "7mm", "8mm", "9mm")) \
            and mo.string[st - 1:st] == "(" and mo.string[en:en + 1] == ")":
        return mo.group(0)                                   # ham band names: «47.088 GHz (6mm)»
    p1, n1, sep, p2, n2 = mo.group("p1", "n1", "sep", "p2", "n2")
    mm_txt = mo.group("all").rstrip() + " mm"
    i1 = p1 + _signed(n1)
    in_txt = i1 + (sep + p2 + _inch_str(_f(n2), _decimals(n2)) if n2 else "") + " in"
    return f"{in_txt} ({mm_txt})" if inch_first(system) else f"{mm_txt} ({in_txt})"


_DONE = re.compile(r"((?:\bin|\d\")\s?\([^()]*\bmm\))")           # «… in (18.40 mm)»: already converted


@functools.lru_cache(maxsize=50000)
def _dual_cached(s: str, system: str) -> str:
    parts = _DONE.split(s)
    return "".join(x if i % 2 else _RX.sub(lambda mo: _sub(mo, system), x) for i, x in enumerate(parts))


def dual(s, system: str | None = None):
    """Every «N mm» of `s` also in inches (chosen unit first); anything else is returned unchanged."""
    if not isinstance(s, str) or "mm" not in s or "base64," in s:
        return s
    return _dual_cached(s, system or _sys)


def dual_rows(data):
    """Tables: texts converted; a numeric column «… (mm)» gets a twin column «… (in)» next to it."""
    if isinstance(data, list) and data and all(isinstance(r, dict) for r in data):
        out = []
        for r in data:
            row = {}
            for k, v in r.items():
                ks = k if isinstance(k, str) else k
                if isinstance(ks, str) and "(mm)" in ks and isinstance(v, (int, float)) and not isinstance(v, bool):
                    nd = 3
                    kin = ks.replace("(mm)", "(in)")
                    if inch_first():
                        row[kin] = round(v / IN, nd + 1)
                        row[ks] = v
                    else:
                        row[ks] = v
                        row[kin] = round(v / IN, nd + 1)
                else:
                    row[dual(k)] = dual(v) if isinstance(v, str) else v
            out.append(row)
        return out
    if isinstance(data, dict):
        return {dual(k): ([dual(x) for x in v] if isinstance(v, list) else dual(v)) for k, v in data.items()}
    return data


_DIM = re.compile(r"(?<![A-Za-z0-9_.\[/])([-−]?\d+\.\d+)(?![\d\]]|\s?(?:mm|in\b|GHz|dB|λ|°|%|\"|\s?\[))")


def dims_text(s: str, system: str | None = None, stacked: bool = False) -> str:
    """Dimension texts of the drawings: every decimal number (a length in mm) as «18.40 [0.724]» / «0.724 [18.40]».
    Integers (d1, 4×), angles, frequencies and texts already converted are left alone."""
    if not isinstance(s, str):
        return s
    if not stacked or "\n" in s:
        return _DIM.sub(lambda mo: dim(_f(mo.group(1)), _decimals(mo.group(1)), system), s)
    # stacked (crowded dimensions): the chosen unit on the line, the other one on a second line, in brackets
    first, second = [], []

    def rep(mo):
        v, nd = _f(mo.group(1)), _decimals(mo.group(1))
        a, b = dim(v, nd, system).split(" [")
        second.append("[" + b)
        return a
    first = _DIM.sub(rep, s)
    return first + ("\n" + " ".join(second) if second else "")


_CALL = re.compile(r"(Ø\s?|prof\.\s?|depth\s?)(\d+(?:\.\d+)?)(?![\d\]]|\s?(?:mm|in\b|\"|\[))")


def callout_text(s: str, system: str | None = None) -> str:
    """Hole callouts of the drawings («Ø3.4 passante, lamatura Ø6.5 prof. 3.4»): diameters and depths in both units."""
    if not isinstance(s, str):
        return s
    return _CALL.sub(lambda mo: mo.group(1) + dim(_f(mo.group(2)), max(1, _decimals(mo.group(2))), system), s)
