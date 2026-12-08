# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Feed Doppia Gola JNY: a new dual-mode (TE11 + TM11) feed, IZ0JNY 2026-12-08.

Cross-section (inner wall, z from the input guide towards the aperture):

    input guide Ø Di  ->  step to Ø Ds = Di + 2 (lip + wg) at z_f (TM11 launcher)  ->  phasing cylinder Ø Ds, length Lp
    ->  cone Ds -> Dap, length Lc  ->  aperture Ø Dap

Two axial (forward-facing) grooves, both cut from the front with a face-grooving insert:

  * throat groove ("gola di gola"): in the step face, against the cylinder wall, width wg, depth dg (backwards).
    It loads the step: the TM11 that the step launches gets an amplitude AND a phase set by the groove, so the
    phasing section can be shorter and the dual-mode band wider than a plain Potter step.
  * aperture groove ("gola di bocca"): a ring around the rim (rim wall t), width wa, depth da, outer lip at
    z_ap + ax. It equalises the E and H planes (cross-pol) and cuts the rearward spillover (low noise).

The body is one solid of revolution turned from a bar (aluminium 6082). CNC limits are set at 47.088 GHz
(λ 6.367 mm): grooves ≥ 1.0 mm (0.157 λ), lips / walls ≥ 0.8 mm (0.126 λ); at 24 GHz everything is 2× larger.
"""
from __future__ import annotations

import numpy as np

from feedlab import geometry
from feedlab.waveguide import wavelength_mm

T_MIN = 0.126          # λ: 0.80 mm at 47.088 GHz (lip, rim wall, outer wall)
W_MIN = 0.157          # λ: 1.00 mm at 47.088 GHz (groove width, standard grooving insert)

KEYS = ["Di", "lip", "wg", "dg", "Lp", "Lc", "Dap", "wa", "da", "ax"]
BOUNDS = [(0.70, 0.84), (T_MIN, 0.45), (W_MIN, 0.40), (0.08, 0.50), (0.0, 2.5), (0.0, 3.5), (1.30, 2.60),
          (W_MIN, 0.50), (0.08, 0.55), (-0.30, 0.45)]
# 11th optional quote: rim = metal between the aperture and the aperture groove (default T_MIN)
KEYS_X = KEYS + ["rim"]
BOUNDS_X = BOUNDS[:1] + [(T_MIN, 0.60)] + BOUNDS[2:6] + [(1.30, 2.80)] + BOUNDS[7:] + [(T_MIN, 0.60)]
SEED_TRI = [0.76, 0.30, 0.20, 0.30, 0.8, 2.0, 2.10, 0.25, 0.25, 0.0, T_MIN]   # tri-mode start: Ds 1.76 λ > TE12 cut-off
SEED = [0.76, 0.16, 0.20, 0.25, 0.9, 1.6, 1.80, 0.25, 0.25, 0.0]


def build(x, f_ghz: float, fD: float | None = None, L_guide: float | None = None) -> geometry.FeedGeometry:
    """Geometry of a point x (λ, order KEYS) at f_ghz. Raises ValueError if not machinable."""
    lam = wavelength_mm(f_ghz)
    Di, lip, wg, dg, Lp, Lc, Dap, wa, da, ax = [float(v) * lam for v in x[:10]]
    t = T_MIN * lam
    rim = float(x[10]) * lam if len(x) > 10 else t
    Ds = Di + 2 * (lip + wg)                              # step Ø: bore + lip + throat groove (TM11 needs > 1.22 λ)
    ai, a_s, Rap = Di / 2, Ds / 2, Dap / 2
    if Rap < a_s - 1e-9:
        raise ValueError("aperture smaller than the phasing cylinder")
    base = max(t, 0.12 * lam)                             # metal under the throat groove bottom
    z_f = max(lam, dg + base)                             # step plane (input guide ≥ 1 λ)
    z_c = z_f + Lp                                        # cylinder -> cone
    z_ap = z_c + Lc
    if da > z_ap - (z_f - dg) - base:                     # aperture groove must not reach the throat groove
        raise ValueError("aperture groove too deep for the horn length")
    r_g = Rap + rim                                        # aperture groove inner radius
    R = r_g + wa + max(t, geometry.wall_default(f_ghz))   # outer radius of the body
    z_top = z_ap + ax
    # metal "skyline" in (r, z)
    poly = [(ai, 0.0), (ai, z_f), (a_s - wg, z_f), (a_s - wg, z_f - dg), (a_s, z_f - dg), (a_s, z_c), (Rap, z_ap),
            (r_g, z_ap), (r_g, z_ap - da), (r_g + wa, z_ap - da), (r_g + wa, z_top), (R, z_top), (R, 0.0)]
    clean = [poly[0]]
    for p in poly[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-9 or abs(p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    profile = [(0.0, ai), (z_f, ai), (z_f, a_s), (z_c, a_s), (z_ap, Rap)]
    params = {"Di": Di, "Ds": Ds, "wg": wg, "dg": dg, "lip": lip, "Lp": Lp, "Lc": Lc, "Dap": Dap, "wa": wa, "da": da,
              "ax": ax, "rim": rim, "z_step": z_f, "outer_diam": 2 * R, "length": max(z_ap, z_top), "wall": t}
    if fD is not None:
        params["fD"] = fD
    notes = ["Feed Doppia Gola JNY (IZ0JNY 2026): dual-mode con gola assiale nello scalino e gola assiale alla bocca"]
    z_end = max(z_ap, z_top)
    return geometry.FeedGeometry("doppia_gola_jny", f_ghz, params, profile, [np.array(clean)], z_end, Rap, ai, R,
                                 notes)


# ------------------------------------------------------------------------------------------------ version 2
# Double-Groove v2 (2026-12-08, after the λ/24 runs): the smooth dual-mode core that works best (Skobelev-type:
# over-moded input Di, small step to Ds, one cone) and BOTH grooves around the aperture, concentric, forward facing:
# groove 1 (inner, width w1, depth d1) after a rim of thickness rim, a wall t12, groove 2 (w2, d2), outer wall.
# The two lips can stand forward/back of the aperture (ax1 for the wall between the grooves, ax2 for the outer
# wall). Two coupled λ/4-ish cavities = a two-pole reactive surface around the mouth: steeper roll-off of the
# pattern at the dish rim (less spillover) with the flat-top of the dual-mode beam (taper).
KEYS2 = ["Di", "Ds", "Lp", "Lc", "Dap", "rim", "w1", "d1", "t12", "w2", "d2", "ax1", "ax2"]
BOUNDS2 = [(0.95, 1.10), (1.22, 1.50), (0.0, 1.5), (1.0, 4.0), (1.30, 2.40), (T_MIN, 0.50), (W_MIN, 0.50), (0.05, 0.55),
           (T_MIN, 0.50), (W_MIN, 0.50), (0.05, 0.55), (-0.40, 0.50), (-0.40, 0.50)]
SEED2 = [1.021, 1.302, 0.0, 2.90, 1.78, T_MIN, 0.25, 0.25, T_MIN, 0.25, 0.25, 0.0, 0.0]


def build2(x, f_ghz: float, fD: float | None = None) -> geometry.FeedGeometry:
    lam = wavelength_mm(f_ghz)
    Di, Ds, Lp, Lc, Dap, rim, w1, d1, t12, w2, d2, ax1, ax2 = [float(v) * lam for v in x]
    t = T_MIN * lam
    ai, a_s, Rap = Di / 2, Ds / 2, Dap / 2
    if a_s < ai + 1e-6 or Rap < a_s - 1e-9:
        raise ValueError("profile not increasing")
    z_f = lam                                              # input guide 1 λ
    z_c, z_ap = z_f + Lp, z_f + Lp + Lc
    r1 = Rap + rim                                         # groove 1 inner radius
    r2 = r1 + w1 + t12                                     # groove 2 inner radius
    R = r2 + w2 + max(t, geometry.wall_default(f_ghz))
    zb1, zb2 = z_ap - d1, z_ap - d2                        # groove bottoms (from the aperture plane)
    if min(zb1, zb2) < z_f * 0.5:
        raise ValueError("grooves too deep for the horn length")
    z1, z2 = z_ap + ax1, z_ap + ax2                        # tops of the wall between the grooves / outer wall
    if z1 - max(zb1, zb2) < t or z2 - zb2 < t:
        raise ValueError("lip lower than its groove bottom")
    poly = [(ai, 0.0), (ai, z_f), (a_s, z_f), (a_s, z_c), (Rap, z_ap), (r1, z_ap), (r1, zb1), (r1 + w1, zb1),
            (r1 + w1, z1), (r2, z1), (r2, zb2), (r2 + w2, zb2), (r2 + w2, z2), (R, z2), (R, 0.0)]
    clean = [poly[0]]
    for p in poly[1:]:
        if abs(p[0] - clean[-1][0]) > 1e-9 or abs(p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    z_end = max(z_ap, z1, z2)
    profile = [(0.0, ai), (z_f, ai), (z_f, a_s), (z_c, a_s), (z_ap, Rap)]
    params = {"Di": Di, "Ds": Ds, "Lp": Lp, "Lc": Lc, "Dap": Dap, "rim": rim, "w1": w1, "d1": d1, "t12": t12,
              "w2": w2, "d2": d2, "ax1": ax1, "ax2": ax2, "outer_diam": 2 * R, "length": z_end, "wall": t}
    return geometry.FeedGeometry("double_groove", f_ghz, params, profile, [np.array(clean)], z_end, Rap, ai, R,
                                 ["Feed Double-Groove IZ0JNY v2"])
