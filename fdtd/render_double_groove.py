# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Quoted cross-section of the Feed Double Groove IZ0JNY (final design, with the guide and base behind the head):

    python fdtd/render_double_groove.py          # fdtd/results/double_groove/Feed_Double-Groove_IZ0JNY_<band>GHz.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import double_groove as dg  # noqa: E402
import double_groove_243 as d243  # noqa: E402

from feedlab.waveguide import wavelength_mm  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "double_groove"
NAMES = {"Di": "Ø ingresso", "Ds": "Ø dopo lo scalino", "Lc": "lunghezza cono", "Dap": "Ø bocca",
         "rim": "bordo bocca", "w1": "larghezza gola 1", "d1": "profondità gola 1", "t12": "parete tra le gole",
         "w2": "larghezza gola 2", "d2": "profondità gola 2", "ax1": "parete tra le gole rispetto alla bocca",
         "ax2": "parete esterna rispetto alla bocca", "outer_diam": "Ø esterno", "L_guide": "guida dietro la testa",
         "length": "lunghezza totale"}


def render(x, f, out):
    lam = wavelength_mm(f)
    g = dg.build(x, f, L_guide=lam)
    p = g.params
    fig, (ax, at) = plt.subplots(1, 2, figsize=(13, 6.2), dpi=150, gridspec_kw={"width_ratios": [2.1, 1]})
    for poly in g.polygons:
        for s in (1, -1):
            ax.add_patch(Polygon([(z, s * r) for r, z in poly], closed=True, fc="#b8c4cf", ec="#2b3a4a", lw=1.0))
    ax.axhline(0, color="k", lw=0.6, ls="-.")
    R = max(g.outer_radius, p.get("flange_diam", 0) / 2)
    z_ap = p["L_guide"] + lam + p["Lp"] + p["Lc"]
    kw = dict(fontsize=8.5, color="#a3190f", arrowprops=dict(arrowstyle="->", color="#a3190f", lw=0.9))
    r1 = p["Dap"] / 2 + p["rim"]
    r2 = r1 + p["w1"] + p["t12"]
    ax.annotate("groove 1", xy=(z_ap - 0.5 * p["d1"], r1 + p["w1"] / 2), xytext=(z_ap * 0.55, R * 1.35), **kw)
    ax.annotate("groove 2", xy=(z_ap - 0.5 * p["d2"], r2 + p["w2"] / 2), xytext=(z_ap * 0.80, R * 1.35), **kw)
    ax.annotate("scalino (TM11)", xy=(p["L_guide"] + lam, (p["Di"] + p["Ds"]) / 4), xytext=(z_ap * 0.2, -R * 1.35), **kw)
    ax.annotate("bordo sporgente", xy=(z_ap, -p["Dap"] / 2 - p["rim"] / 2), xytext=(z_ap * 0.62, -R * 1.35), **kw)
    ax.set_aspect("equal")
    ax.set_xlim(-1, z_ap * 1.08)
    ax.set_ylim(-R * 1.55, R * 1.55)
    ax.set_xlabel("z (mm)")
    ax.set_ylabel("r (mm)")
    ax.grid(alpha=0.25)
    ax.set_title(f"Feed Double Groove IZ0JNY, {f:g} GHz (Andrew 243, f/D eq 0.69 = offset 0.6)", fontsize=10)
    at.axis("off")
    rows = [(NAMES[k], f"{p[k]:+.2f}" if k.startswith("ax") else f"{p[k]:.2f}", f"{p[k] / lam:+.3f}" if k.startswith("ax")
             else f"{p[k] / lam:.3f}") for k in NAMES if k in p]
    tb = at.table(cellText=rows, colLabels=["quota", "mm", "λ"], loc="center", colWidths=[0.62, 0.19, 0.19])
    tb.auto_set_font_size(False)
    tb.set_fontsize(8)
    tb.scale(1, 1.25)
    at.set_title("quote (gole e pareti: CNC al tornio, inserto da gola)", fontsize=9)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    x = d243.best_x(d243.TAG, dg.KEYS)
    for f in (24.048, 47.088):
        render(x, f, OUT / f"Feed_Double-Groove_IZ0JNY_{f:g}GHz.png")
