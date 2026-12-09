# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Tri-mode feed with two steps (study, 2026-12-09): TE11 + TM11 + TE12 for a flatter-topped beam than a dual-mode.

Inner wall, z from the input towards the aperture (smooth, turned from a bar):

    input bore Ø Di (1 λ, TE11 only)  ->  step 1 to Ø Ds1 (> 1.22 λ: launches TM11)  ->  cylinder L1
    ->  step 2 to Ø Ds2 (> 1.70 λ: launches TE12)  ->  cylinder L2  ->  cone Lc  ->  aperture Ø Dap

L1 and L2 set the phases of TM11 and TE12 against TE11 at the aperture. Ds2 under 1.70 λ turns the second step into
a plain dual-mode correction, so the optimiser can also fall back to a two-step dual-mode horn.
"""
from __future__ import annotations

from feedlab import geometry
from feedlab.waveguide import wavelength_mm

KEYS = ["Di", "Ds1", "L1", "Ds2", "L2", "Lc", "Dap"]
BOUNDS = [(0.95, 1.10), (1.24, 1.60), (0.0, 2.5), (1.55, 2.40), (0.0, 2.5), (0.0, 4.0), (1.55, 2.80)]
SEED = [1.04, 1.30, 0.60, 1.80, 0.50, 1.50, 2.10]


def build(x, f_ghz: float, fD: float | None = None) -> geometry.FeedGeometry:
    lam = wavelength_mm(f_ghz)
    Di, Ds1, L1, Ds2, L2, Lc, Dap = [float(v) * lam for v in x]
    if not (Di < Ds1 < Ds2 <= Dap + 1e-9):
        raise ValueError("profile not increasing")
    z1 = lam
    z2 = z1 + L1
    z3 = z2 + L2
    z4 = z3 + Lc
    prof = [(0.0, Di / 2), (z1, Di / 2), (z1, Ds1 / 2), (z2, Ds1 / 2), (z2, Ds2 / 2), (z3, Ds2 / 2), (z4, Dap / 2)]
    clean = [prof[0]]
    for p in prof[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-9 or abs(p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    params = {"Di": Di, "Ds1": Ds1, "L1": L1, "Ds2": Ds2, "L2": L2, "Lc": Lc, "Dap": Dap}
    if fD is not None:
        params["fD"] = fD
    t = geometry.wall_default(f_ghz)
    return geometry._finish("tri_mode", f_ghz, params, clean, t, notes=["Feed tri-mode a due gradini (studio)"],
                            flange=False)
