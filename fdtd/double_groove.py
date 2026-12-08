# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Feed Double Groove IZ0JNY: a dual-mode feed with two concentric axial grooves around the aperture (2026-12-08).

Cross-section (inner wall, z from the input towards the aperture):

    input bore Ø Di (1 λ)  ->  small step to Ø Ds (launches TM11 next to TE11)  ->  cylinder Lp  ->  cone Lc
    ->  aperture Ø Dap

Around the aperture, in the front face of the body, two concentric axial (forward-facing) grooves:
rim (metal between the aperture and groove 1, its top is the aperture plane z_ap), groove 1 (width w1), wall t12
(its top at z_ap + ax1), groove 2 (width w2), outer wall (top at z_ap + ax2). Each groove depth is measured from
the lower of its two lips (d1 from min(z_ap, z_ap + ax1), d2 from min(z_ap + ax1, z_ap + ax2)): with ax < 0 the
grooves sit behind a protruding rim, the best place found at λ/24 (setback 0.15 λ: +0.6 points over the grooves
flush with the aperture). Two coupled λ/4-ish cavities make a
two-pole reactive surface around the mouth: the pattern rolls off faster at the dish rim (less spillover, lower
antenna temperature) while the dual-mode beam keeps its flat top (taper).

One solid of revolution turned from a bar (aluminium 6082); the grooves are cut from the front with a face
grooving insert. CNC limits set at 47.088 GHz (λ 6.367 mm): grooves ≥ 1.0 mm (0.157 λ), walls ≥ 0.8 mm (0.126 λ);
at 24 GHz everything is 2× larger.

History: a first version had one groove in the step face (TM11 control) and one at the mouth; at λ/24 it stopped
at 77.8 % (G/T-η on the 243), below the plain optimised Skobelev (79.6 %), and was dropped (Ivan, 2026-12-08).
"""
from __future__ import annotations

import numpy as np

from feedlab import geometry
from feedlab.waveguide import wavelength_mm

T_MIN = 0.126          # λ: 0.80 mm at 47.088 GHz (rim, wall between the grooves, outer wall)
W_MIN = 0.157          # λ: 1.00 mm at 47.088 GHz (groove width, standard grooving insert)

KEYS = ["Di", "Ds", "Lp", "Lc", "Dap", "rim", "w1", "d1", "t12", "w2", "d2", "ax1", "ax2"]
BOUNDS = [(0.95, 1.10), (1.22, 1.50), (0.0, 1.5), (1.0, 4.0), (1.30, 2.40), (T_MIN, 0.50), (W_MIN, 0.50),
          (0.05, 0.55), (T_MIN, 0.50), (W_MIN, 0.50), (0.05, 0.55), (-0.70, 0.50), (-0.70, 0.50)]
# start: the λ/24 optimised Skobelev core (G/T on the 243) with two λ/4-ish grooves set back 0.15 λ (79.5 %)
SEED = [1.021, 1.302, 0.0, 2.90, 1.78, T_MIN, 0.25, 0.28, T_MIN, 0.25, 0.22, -0.15, -0.15]


def build(x, f_ghz: float, fD: float | None = None, L_guide: float = 0.0) -> geometry.FeedGeometry:
    """Geometry of a point x (λ, order KEYS) at f_ghz. L_guide > 0 adds the circular guide and the base (flange
    drilling of FeedLab) behind the head, as for the Axial Corrugated. Raises ValueError if not machinable."""
    lam = wavelength_mm(f_ghz)
    Di, Ds, Lp, Lc, Dap, rim, w1, d1, t12, w2, d2, ax1, ax2 = [float(v) * lam for v in x]
    t = T_MIN * lam
    ai, a_s, Rap = Di / 2, Ds / 2, Dap / 2
    if a_s < ai + 1e-6 or Rap < a_s - 1e-9:
        raise ValueError("profile not increasing")
    z_f = lam                                              # input bore 1 λ
    z_c, z_ap = z_f + Lp, z_f + Lp + Lc
    r1 = Rap + rim                                         # groove 1 inner radius
    r2 = r1 + w1 + t12                                     # groove 2 inner radius
    R = r2 + w2 + max(t, geometry.wall_default(f_ghz))
    z1, z2 = z_ap + ax1, z_ap + ax2                        # tops of the wall between the grooves / outer wall
    zb1, zb2 = min(z_ap, z1) - d1, min(z1, z2) - d2        # groove bottoms (from the lower lip of each groove)
    if min(zb1, zb2) < z_f * 0.5:
        raise ValueError("grooves too deep for the horn length")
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
    if fD is not None:
        params["fD"] = fD
    notes = ["Feed Double Groove IZ0JNY"]
    if L_guide <= 0:
        return geometry.FeedGeometry("double_groove", f_ghz, params, profile, [np.array(clean)], z_end, Rap, ai, R,
                                     notes)
    tube = geometry._finish("double_groove", f_ghz, {"wall": geometry.wall_default(f_ghz)}, [(0.0, ai), (L_guide, ai)],
                            geometry.wall_default(f_ghz))
    L_g = tube.profile[-1][0]
    head = np.array([(r, z + L_g) for r, z in clean])
    profile = [(0.0, ai)] + [(z + L_g, r) for z, r in profile]
    params = {**params, "L_guide": L_g, "length": z_end + L_g,
              **{k: tube.params[k] for k in ("flange_diam", "flange_thickness") if k in tube.params}}
    return geometry.FeedGeometry("double_groove", f_ghz, params, profile, [tube.polygons[0], head], z_end + L_g, Rap,
                                 ai, R, notes + list(tube.notes))
