# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Cross-section sketch of the Feed Doppia Gola JNY: python fdtd/render_doppia_gola.py [x_json] [f_ghz] [out.png]"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doppia_gola as dg  # noqa: E402


def render(x, f, out, title=None):
    g = dg.build(x, f)
    p = g.params
    poly = g.polygons[0]
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=150)
    for s in (1, -1):
        ax.add_patch(Polygon([(z, s * r) for r, z in poly], closed=True, fc="#b8c4cf", ec="#2b3a4a", lw=1.2))
    zf, zc, zap = p["z_step"], p["z_step"] + p["Lp"], p["z_step"] + p["Lp"] + p["Lc"]
    ai, a_s, Rap, R = p["Di"] / 2, p["Ds"] / 2, p["Dap"] / 2, p["outer_diam"] / 2
    ax.axhline(0, color="k", lw=0.6, ls="-.")
    kw = dict(fontsize=9, color="#a3190f", arrowprops=dict(arrowstyle="->", color="#a3190f", lw=1))
    ax.annotate("throat groove\n(scanalatura assiale nello scalino:\nregola ampiezza e fase del TM11)",
                xy=(zf - p["dg"] / 2, a_s - p["wg"] / 2), xytext=(zf - 0.2 * zap, R * 1.25), **kw)
    ax.annotate("aperture groove\n(scanalatura assiale attorno al bordo:\nE = H, meno spillover all'indietro)",
                xy=(zap - p["da"] / 2, Rap + p["rim"] + p["wa"] / 2), xytext=(zap * 0.62, R * 1.25), **kw)
    ax.annotate("scalino TE11 → TE11 + TM11", xy=(zf, (ai + a_s) / 2 - p["wg"] / 2), xytext=(zf * 0.15, -R * 1.25), **kw)
    ax.annotate("cilindro di fasatura", xy=((zf + zc) / 2, -a_s), xytext=((zf + zc) / 2, -R * 1.42), **kw)
    ax.annotate("cono", xy=((zc + zap) / 2, -(a_s + Rap) / 2), xytext=((zc + zap) / 2 + 2, -R * 1.25), **kw)
    ax.text(zf * 0.3, 0.12 * ai, "guida Ø Di", fontsize=8, ha="center")
    ax.text(zap + 1, -0.05 * R, "bocca\nØ Dap", fontsize=8)
    ax.set_aspect("equal")
    ax.set_xlim(-1, zap + 0.35 * zap)
    ax.set_ylim(-R * 1.6, R * 1.6)
    ax.set_xlabel("z (mm)")
    ax.set_ylabel("r (mm)")
    ax.set_title(title or f"Feed Double-Groove IZ0JNY, spaccato indicativo a {f:g} GHz (Ø {2 * R:.1f} mm, L {g.length:.1f} mm)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    x = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] else dg.SEED
    f = float(sys.argv[2]) if len(sys.argv) > 2 else 24.048
    render(x, f, sys.argv[3] if len(sys.argv) > 3 else f"fdtd/results/doppia_gola/schizzo_{f:g}GHz.png")


def render2(x, f, out, title=None):
    """Sketch of the v2 (two aperture grooves)."""
    g = dg.build2(x, f)
    p = g.params
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=150)
    for s in (1, -1):
        ax.add_patch(Polygon([(z, s * r) for r, z in g.polygons[0]], closed=True, fc="#b8c4cf", ec="#2b3a4a", lw=1.2))
    lam = 299.792458 / f
    zf = lam
    zap = zf + p["Lp"] + p["Lc"]
    Rap, R = p["Dap"] / 2, p["outer_diam"] / 2
    r1 = Rap + p["rim"]
    r2 = r1 + p["w1"] + p["t12"]
    ax.axhline(0, color="k", lw=0.6, ls="-.")
    kw = dict(fontsize=9, color="#a3190f", arrowprops=dict(arrowstyle="->", color="#a3190f", lw=1))
    ax.annotate("groove 1", xy=(zap - p["d1"] / 2, r1 + p["w1"] / 2), xytext=(zap * 0.55, R * 1.3), **kw)
    ax.annotate("groove 2\n(due scanalature assiali concentriche attorno alla bocca)", xy=(zap - p["d2"] / 2, r2 + p["w2"] / 2),
                xytext=(zap * 0.72, R * 1.15), **kw)
    ax.annotate("scalino TE11 → TE11 + TM11", xy=(zf, (p["Di"] + p["Ds"]) / 4), xytext=(2, -R * 1.3), **kw)
    ax.annotate("cono di fasatura", xy=(zf + p["Lp"] + p["Lc"] / 2, -(p["Ds"] / 2 + Rap) / 2), xytext=(zap * 0.62, -R * 1.3), **kw)
    ax.set_aspect("equal")
    ax.set_xlim(-1, zap * 1.3)
    ax.set_ylim(-R * 1.6, R * 1.6)
    ax.set_xlabel("z (mm)")
    ax.set_ylabel("r (mm)")
    ax.set_title(title or f"Feed Double-Groove IZ0JNY v2, spaccato indicativo a {f:g} GHz (Ø {2 * R:.1f} mm, L {g.length:.1f} mm)")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out)
    print(out)
