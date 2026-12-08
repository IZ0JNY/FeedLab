# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Iterative openEMS optimisation of a feed family for a dish f/D.

    python fdtd/optimize.py --family w2imu --fD 0.6 --budget 60
    python fdtd/optimize.py --family dualflare --fD 0.7 --method de --budget 150
    python fdtd/optimize.py --family profile --fD 0.6 --seed-mm      # seed from the fast mode-matching search
    python fdtd/optimize.py --family w2imu --fD 0.6 --confirm        # best design again at fine mesh

All dimensions are in wavelengths (the result scales to every band with the same f/D); the simulation
runs at --f0 (default 10.368 GHz). Every openEMS run is cached in fdtd/runs/<hash>/, so an interrupted
optimisation restarts where it stopped (Nelder-Mead and DE with a fixed seed replay the same points).
Every evaluation is appended to fdtd/results/<family>_fD<fD>.jsonl; the best one to *_best.json.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fdtd_eval as fe  # noqa: E402

from feedlab import geometry, horns, synth  # noqa: E402
from feedlab.waveguide import wavelength_mm  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"


# --------------------------------------------------------------------------------------------- families
# Each family: parameter names, bounds (in λ or degrees), a literature seed for a given f/D, and a builder.
class Family:
    name = ""
    keys: list[str] = []
    bounds: list[tuple[float, float]] = []

    def seed(self, fD: float) -> list[float]:
        raise NotImplementedError

    def seeds(self, fD: float) -> list[list[float]]:
        """Published designs of the family; the search starts from the best of them (openEMS)."""
        return [self.seed(fD)]

    def build(self, x, f0: float, fD: float):
        raise NotImplementedError


class W2IMU(Family):
    """Smooth-wall dual-mode horn: input guide A, cone of half-angle alpha, phasing section B x C (W1GHZ 6.5)."""
    name = "w2imu"
    keys = ["A", "B", "alpha_deg", "C"]
    bounds = [(0.70, 0.82), (1.20, 2.00), (8.0, 45.0), (0.3, 4.5)]

    def seed(self, fD):
        d = horns.w2imu(10.0, fD=fD)
        lam = wavelength_mm(10.0)
        return [d.dims_mm["input_diam"] / lam, d.dims_mm["aperture_diam_B"] / lam, d.dims_mm["flare_half_deg"],
                d.dims_mm["phasing_length_C"] / lam]

    def seeds(self, fD):
        out = [self.seed(fD)]
        lam = wavelength_mm(10.0)
        try:
            d = horns.w2imu_oe2igl(10.0, 4 * math.degrees(math.atan(1 / (4 * fD)))).dims_mm
            out.append([d["input_diam_A"] / lam, d["aperture_diam_B"] / lam, d["flare_half_deg"], d["length_C"] / lam])
        except Exception:
            pass
        return out

    def build(self, x, f0, fD):
        lam = wavelength_mm(f0)
        A, B, a, C = x
        return geometry.build("w2imu", f0, fD=fD, A=A * lam, B=B * lam, alpha=a, C=C * lam)


class DualFlare(Family):
    """Step + cone 1 + phasing cylinder + cone 2 (feedlab.geometry 'iz0jny')."""
    name = "dualflare"
    keys = list(synth.DF_KEYS)
    bounds = [(0.70, 0.80), (0.80, 1.25), (0.0, 0.6), (1.2, 2.0), (0.1, 1.5), (0.3, 2.5), (1.2, 2.6), (0.3, 3.0)]

    def seed(self, fD):
        fds = sorted(geometry.IZ0JNY_TABLE)
        x = float(min(max(fD, fds[0]), fds[-1]))
        v = [float(np.interp(x, fds, [geometry.IZ0JNY_TABLE[k][i] for k in fds])) for i in range(7)]
        return [0.76] + v

    def build(self, x, f0, fD):
        return geometry.build("iz0jny", f0, fD=fD, **synth.df_params(x, wavelength_mm(f0)))


class ProfileFamily(Family):
    """Free monotone PCHIP profile with an optional input step (feedlab.synth)."""
    name = "profile"
    keys = ["Di", "Ds", "Ls", "L", "Dap"] + [f"s{i}" for i in range(synth.K)]
    bounds = list(synth.BOUNDS)

    def seed(self, fD):
        # conical-ish start: Di 0.76, small step, 3.5 λ long, aperture from W2IMU's rule
        return [0.76, 0.95, 0.2, 3.5, min(2.35 * fD, 2.5)] + [0.5] * synth.K

    def build(self, x, f0, fD):
        return synth.geometry_for(synth.vec_to_profile(x), f0)


class AxialCorrugated(Family):
    """8 axial slots on a stepped face (CT1DMK concept, OE2IGL design guide v1.4). Slot width as a fraction
    of the pitch (the wall between slots stays positive); d2…d8 share one depth."""
    name = "axial_corrugated"
    keys = ["pitch", "w_frac", "axi", "delta", "Di", "Ds", "d1", "dk"]
    bounds = [(0.18, 0.48), (0.40, 0.90), (-0.05, 0.40), (0.0, 0.25), (0.62, 0.90), (0.62, 1.30), (0.15, 0.60),
              (0.18, 0.32)]

    def seed(self, fD):
        lam = wavelength_mm(10.0)
        d = horns.axial_corrugated_oe2igl(10.0, 4 * math.degrees(math.atan(1 / (4 * fD)))).dims_mm
        return [d["pitch"] / lam, d["w"] / d["pitch"], d["axi"] / lam, d["delta"] / lam, d["Di"] / lam,
                d["Ds"] / lam, d["d1"] / lam, d["d2_to_d8"] / lam]

    def build(self, x, f0, fD):
        lam = wavelength_mm(f0)
        pitch, wf, axi, delta, Di, Ds, d1, dk = x
        kw = {"pitch": pitch * lam, "w": wf * pitch * lam, "axi": axi * lam, "delta": delta * lam, "Di": Di * lam,
              "Ds": Ds * lam, "d1": d1 * lam, **{f"d{k}": dk * lam for k in range(2, 9)}}
        return geometry.build("axial_corrugated", f0, fD=fD, **kw)


class AxialCorrugatedP4(AxialCorrugated):
    """Axial Corrugated with the slot pitch fixed at λ/4 (Ivan, 2026-11-29): the other 7 quotes free."""
    name = "axial_corrugated_p4"
    PITCH = 0.25
    keys = AxialCorrugated.keys[1:]
    bounds = AxialCorrugated.bounds[1:]

    def full(self, x):
        return [self.PITCH, *x]

    def seed(self, fD):
        return super().seed(fD)[1:]

    def build(self, x, f0, fD):
        return super().build(self.full(x), f0, fD)


class AxialCorrugatedCNC47(AxialCorrugated):
    """Axial Corrugated for 47.088 GHz with lathe-friendly slots (Ivan, 2026-11-29): slot width w ≥ 1.0 mm and tooth
    t ≥ 0.8 mm at 47.088 GHz (λ 6.367 mm), pitch = w + t free. Quotes in λ; meant for 47 GHz only."""
    name = "axial_corrugated_cnc47"
    keys = ["w", "t"] + AxialCorrugated.keys[2:]
    bounds = [(0.157, 0.40), (0.1257, 0.25)] + AxialCorrugated.bounds[2:]

    def full(self, x):
        w, t, *rest = x
        return [w + t, w / (w + t), *rest]

    def seed(self, fD):
        pitch, wf, *rest = super().seed(fD)
        return [max(wf * pitch, 0.157), max((1 - wf) * pitch, 0.1257), *rest]

    def build(self, x, f0, fD):
        return super().build(self.full(x), f0, fD)


class ChokeFamily(Family):
    """Smooth circular horn with coaxial choke ring(s): VE4MA/Kumar (1 ring) or Chaparral (equal rings), for deep
    prime-focus dishes (f/D 0.3-0.45). Horn Ø, ring width, ring depth, ring setback behind the rim (negative =
    the ring opening is ahead of the rim). Ring walls as the horn wall (FeedLab default, CNC-friendly)."""
    keys = ["horn_diam", "ring_width", "ring_depth", "ring_setback"]

    def __init__(self, name, kind, variants, bounds):
        self.name, self.kind, self.variants, self.bounds = name, kind, variants, bounds

    def _x(self, variant):
        lam = wavelength_mm(10.0)
        d = (horns.ve4ma if self.kind == "ve4ma" else horns.chaparral)(10.0, variant).dims_mm
        return [d[k] / lam for k in self.keys]

    def seed(self, fD):
        return self._x(self.variants[0])

    def seeds(self, fD):
        return [self._x(v) for v in self.variants]

    def build(self, x, f0, fD):
        lam = wavelength_mm(f0)
        kw = {k: v * lam for k, v in zip(self.keys, x)}
        kw["ring_wall"] = geometry.wall_default(f0)
        return geometry.build(self.kind, f0, fD=fD, **kw)


VE4MA = ChokeFamily("ve4ma", "ve4ma", ["super", "original", "small"],
                    [(0.62, 1.00), (0.10, 0.90), (0.10, 0.70), (-0.30, 0.70)])
CHAPARRAL = ChokeFamily("chaparral", "chaparral", ["best", "deep_dish"],
                        [(0.62, 1.00), (0.10, 0.45), (0.10, 0.60), (-0.30, 0.70)])

class LargeW2IMU(Family):
    """Large-flare W2IMU (W1GHZ & W1FKF, MUD 2023): input guide A, wide cone alpha (30° published, 60° centre
    drill), aperture B, phasing length C. Smooth wall, one turned part. Bounds open towards small apertures and
    wide flares for deep dishes (f/D 0.35-0.5)."""
    name = "large_w2imu"
    keys = ["A", "B", "alpha_deg", "C"]
    bounds = [(0.70, 0.82), (0.72, 2.10), (5.0, 60.0), (0.0, 4.5)]   # B < A is rejected (failed build)

    def _x(self, B):
        d = horns.large_w2imu_30deg(10.0, B).dims_mm
        lam = wavelength_mm(10.0)
        return [d["input_diam"] / lam, d["aperture_diam_B"] / lam, 30.0, d["length_C"] / lam]

    def seed(self, fD):
        return self._x(1.65)

    def seeds(self, fD):
        return [self._x(1.65), self._x(1.78), [0.76, 1.20, 30.0, 1.0]]

    def build(self, x, f0, fD):
        lam = wavelength_mm(f0)
        A, B, a, C = x
        if B < A + 0.02:
            raise ValueError("aperture smaller than the input guide")
        return geometry.build("large_w2imu", f0, fD=fD, A=A * lam, B=B * lam, alpha=a, C=C * lam)


class DualFlareWide(DualFlare):
    """Dual-Flare with bounds open to small apertures (deep prime-focus dishes, f/D 0.35-0.5): the IZ0JNY table
    starts at f/D 0.6, so the search also starts from a compact guess."""
    name = "dualflare_wide"
    bounds = [(0.70, 0.80), (0.75, 1.25), (0.0, 0.6), (0.80, 1.80), (0.05, 1.5), (0.0, 2.0), (0.80, 2.20), (0.02, 2.0)]

    def seeds(self, fD):
        return [self.seed(fD), [0.76, 0.95, 0.10, 1.05, 0.30, 0.50, 1.15, 0.30], [0.76, 1.00, 0.10, 1.25, 0.40, 0.80, 1.40, 0.50]]


class LargeW2IMU30(LargeW2IMU):
    """Large W2IMU with the published 30° half-angle flare kept fixed: the cone is cut with a standard 60° centre
    drill / countersink (W1GHZ & W1FKF), so only A, B and C are searched."""
    name = "large_w2imu_30"
    bounds = [(0.70, 0.82), (0.72, 2.10), (29.99, 30.01), (0.0, 4.5)]


def rect_wg(f0: float) -> str:
    """WR guide of the pyramidal horn: the first standard guide of the band (WR-90 at 10 GHz, WR-42 at 24 GHz)"""
    from feedlab.waveguide import suggest_rect_wg
    return suggest_rect_wg(f0)[0]


class RectHorn(Family):
    """Pyramidal horn straight from the WR guide (TE10): aperture H (along the broad wall a), aperture E, flare
    length, in λ. The guide is a standard WR of the band, so its size in λ differs from band to band: optimise each
    band (--f0) on its own. 3D openEMS run (fdtd/rect_horn_sim.py)."""
    name = "rect_horn"
    keys = ["aperture_H", "aperture_E", "axial_length"]
    bounds = [(0.90, 2.40), (0.40, 2.40), (0.10, 4.00)]

    def seed(self, fD):
        lam = wavelength_mm(10.0)
        d = horns.rect_feedhorn_g3rpe(10.0, fD, 0.8 * lam, 0.35 * lam).dims_mm
        return [d["aperture_H"] / lam, d["aperture_E"] / lam, d["axial_length"] / lam]

    def seeds(self, fD):
        s = self.seed(fD)
        return [s, [s[0], s[0], s[2]]]                  # G3RPE and the square aperture of the same H width

    def build(self, x, f0, fD):
        lam = wavelength_mm(f0)
        AH, AE, L = x
        return geometry.build_rect(f0, fD, rect_wg(f0), aperture_H=AH * lam, aperture_E=AE * lam, axial_length=L * lam)


class SquareHorn(RectHorn):
    """Square aperture (H = E), only the side and the flare length are searched."""
    name = "square_horn"
    keys = ["aperture", "axial_length"]
    bounds = [(0.90, 2.40), (0.10, 4.00)]

    def seed(self, fD):
        s = RectHorn.seed(self, fD)
        return [s[0], s[2]]

    def seeds(self, fD):
        return [self.seed(fD)]

    def build(self, x, f0, fD):
        return RectHorn.build(self, [x[0], x[0], x[1]], f0, fD)


class DoppiaGola(Family):
    """Feed Doppia Gola JNY (IZ0JNY 2026-12-08): dual-mode step + phasing cylinder + cone, with an axial groove in the
    step face (TM11 amplitude/phase) and an axial groove around the aperture (E/H balance, rearward spillover).
    fdtd/doppia_gola.py; CNC limits at 47.088 GHz (grooves ≥ 1.0 mm, walls ≥ 0.8 mm)."""
    name = "doppia_gola"

    def __init__(self):
        import doppia_gola as dg
        self.dg = dg
        self.keys, self.bounds = list(dg.KEYS), list(dg.BOUNDS)

    def seed(self, fD):
        return list(self.dg.SEED)

    def build(self, x, f0, fD):
        return self.dg.build(x, f0, fD)


class Skobelev(Family):
    """Skobelev 'optimum' dual-mode horn (FeedLab 'skobelev'): input Di, step Ds, cone to Dap over Lf, smooth thin
    wall. Reference for the Double-Groove (same smooth core family, no grooves)."""
    name = "skobelev"
    keys = ["Di", "Ds", "Dap", "Lf"]
    bounds = [(0.95, 1.10), (1.24, 1.50), (1.20, 2.60), (0.3, 6.0)]

    def seed(self, fD):
        lam = wavelength_mm(10.0)
        d = horns.skobelev(10.0, fD=fD).dims_mm
        return [d["input_diam"] / lam, d["step_diam"] / lam, d["aperture_diam"] / lam, d["flare_length"] / lam]

    def build(self, x, f0, fD):
        lam = wavelength_mm(f0)
        Di, Ds, Dap, Lf = x
        return geometry.build("skobelev", f0, fD=fD, Di=Di * lam, Ds=Ds * lam, Dap=Dap * lam, flare_length=Lf * lam)


class DoppiaGolaX(DoppiaGola):
    """Double-Groove with the rim (aperture -> aperture groove) free and room for a tri-mode (TE11 + TM11 + TE12)
    start: step Ø above the TE12 cut-off (1.70 λ), aperture up to 2.8 λ."""
    name = "doppia_gola_x"

    def __init__(self):
        super().__init__()
        self.keys, self.bounds = list(self.dg.KEYS_X), list(self.dg.BOUNDS_X)

    def seed(self, fD):
        return list(self.dg.SEED_TRI)


class DoppiaGolaW(DoppiaGolaX):
    """Double-Groove with an over-moded input like the Skobelev (Di up to 1.10 λ)."""
    name = "doppia_gola_w"

    def __init__(self):
        super().__init__()
        self.bounds = [(0.70, 1.10)] + self.bounds[1:]

    def seed(self, fD):
        return [1.02, 0.14, 0.18, 0.25, 0.05, 2.9, 1.85, 0.25, 0.25, 0.0, 0.126]


class DoubleGroove(Family):
    """Feed Double Groove IZ0JNY (fdtd/double_groove.py): dual-mode core (over-moded input, small step, cone) + two
    concentric axial grooves around the aperture. CNC limits at 47.088 GHz (grooves ≥ 1.0 mm, walls ≥ 0.8 mm)."""
    name = "double_groove"

    def __init__(self):
        import double_groove as dg
        self.dg = dg
        self.keys, self.bounds = list(dg.KEYS), list(dg.BOUNDS)

    def seed(self, fD):
        return list(self.dg.SEED)

    def build(self, x, f0, fD):
        return self.dg.build(x, f0, fD)


FAMILIES = {f.name: f for f in (DoubleGroove(), DoppiaGola(), DoppiaGolaX(), DoppiaGolaW(), Skobelev(), W2IMU(), DualFlare(), ProfileFamily(), AxialCorrugated(), AxialCorrugatedP4(), AxialCorrugatedCNC47(), VE4MA, CHAPARRAL,
                                LargeW2IMU(), DualFlareWide(), LargeW2IMU30(), RectHorn(), SquareHorn())}


# --------------------------------------------------------------------------------------------- objective
class Objective:
    def __init__(self, fam: Family, cfg: fe.EvalConfig, f0: float, log: Path):
        self.fam, self.cfg, self.f0, self.log = fam, cfg, f0, log
        self.lo = np.array([b[0] for b in fam.bounds])
        self.hi = np.array([b[1] for b in fam.bounds])
        bf = log.with_name(log.stem + "_best.json")
        self.best = json.loads(bf.read_text()) if bf.exists() else None     # keep the best of earlier runs
        self.n = 0

    def to_x(self, u):
        return self.lo + np.clip(u, 0, 1) * (self.hi - self.lo)

    def to_u(self, x):
        return (np.asarray(x, float) - self.lo) / (self.hi - self.lo)

    def __call__(self, u):
        x = self.to_x(np.asarray(u, float))
        self.n += 1
        try:
            geo = self.fam.build(x, self.f0, self.cfg.fD)
            r = fe.evaluate(geo, self.cfg, label=f"{self.fam.name} #{self.n}")
        except Exception as e:                      # invalid geometry or failed run: bad, but keep going
            print(f"[{self.n}] failed: {e}", flush=True)
            return 1.0
        r["x"] = dict(zip(self.fam.keys, map(float, x)))
        with open(self.log, "a") as fh:
            fh.write(json.dumps(r, default=float) + "\n")
        if self.best is None or r["fom"] > self.best["fom"]:
            self.best = r
            (self.log.with_name(self.log.stem + "_best.json")).write_text(json.dumps(r, indent=1, default=float))
        print(f"[{self.n}] FOM {r['fom']:.4f} (eta {r['eta_mean']:.4f}, S11max {r['s11_max_db']:.1f} dB, "
              f"L {r['length_lambda']:.2f} λ, {r['wall_s']:.0f} s)  best {self.best['fom']:.4f}  "
              + " ".join(f"{k}={v:.3f}" for k, v in r["x"].items()), flush=True)
        return -r["fom"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--family", choices=sorted(FAMILIES), default="w2imu")
    ap.add_argument("--fD", type=float, default=0.6)
    ap.add_argument("--f0", type=float, default=10.368, help="simulation frequency, GHz (results in λ)")
    ap.add_argument("--band", type=float, default=0.02, help="relative half band for FOM and S11")
    ap.add_argument("--cpl", type=int, default=16, help="mesh cells per wavelength during the search")
    ap.add_argument("--method", choices=["nm", "de"], default="nm")
    ap.add_argument("--budget", type=int, default=60, help="max openEMS runs")
    ap.add_argument("--seed-mm", action="store_true", help="profile family: start from the mode-matching optimum")
    ap.add_argument("--x0", type=str, default="", help="JSON list: start point (λ/deg) instead of the literature seed")
    ap.add_argument("--confirm", action="store_true", help="only re-simulate the best design at --confirm-cpl")
    ap.add_argument("--confirm-cpl", type=int, default=24)
    ap.add_argument("--s11-max", type=float, default=-20.0)
    ap.add_argument("--max-len", type=float, default=12.0, help="length limit, λ")
    ap.add_argument("--dish-lambda", type=float, default=0.0,
                    help="prime focus: dish Ø in λ at f0, adds the central blocking of the feed Ø (0 = none)")
    ap.add_argument("--tag", default="", help="suffix of the result files (e.g. a dish size)")
    ap.add_argument("--cyl", action="store_true", help="BOR feeds: cylindrical mesh (bor_cyl_sim.py) for search and confirm")
    ap.add_argument("--n-alpha", type=int, default=32, help="--cyl: mesh lines in α")
    ap.add_argument("--gt-tsky", type=float, default=0.0, help="low-noise FOM: η × T_ref/T_sys with this sky temperature, K")
    ap.add_argument("--threads", type=int, default=0, help="openEMS threads (0 = all)")
    ap.add_argument("--cyl-sim", type=float, default=0.0, help="--cyl: simulate scaled to this frequency, GHz")
    a = ap.parse_args(argv)

    fam = FAMILIES[a.family]
    cfg = fe.EvalConfig(fD=a.fD, band=a.band, cells_per_lambda=a.cpl, s11_max_db=a.s11_max, max_len_lambda=a.max_len,
                        dish_diam_lambda=a.dish_lambda, cyl=a.cyl, n_alpha=a.n_alpha, cyl_sim_ghz=a.cyl_sim,
                        threads=a.threads, gt_tsky=a.gt_tsky)
    RESULTS.mkdir(parents=True, exist_ok=True)
    tag = f"{fam.name}_fD{a.fD:.2f}" + (f"_{a.tag}" if a.tag else "")
    log = RESULTS / f"{tag}.jsonl"

    if a.confirm:
        best = json.loads((RESULTS / f"{tag}_best.json").read_text())
        x = [best["x"][k] for k in fam.keys]
        cfg.cells_per_lambda = a.confirm_cpl
        out = {}
        cases = [(f"seed{i}", sx) for i, sx in enumerate(fam.seeds(a.fD))] + [("best", x)]
        for name, xx in cases:
            r = fe.evaluate(fam.build(xx, a.f0, a.fD), cfg, label=f"{fam.name} {name} confirm")
            r["x"] = dict(zip(fam.keys, map(float, xx)))
            out[name] = r
            print(f"{name}: eta mean {r['eta_mean']:.4f}  f0 {r['eta_f0']:.4f}  S11max {r['s11_max_db']:.1f} dB")
        (RESULTS / f"{tag}_confirm.json").write_text(json.dumps(out, indent=1, default=float))
        return out

    obj = Objective(fam, cfg, a.f0, log)
    if a.x0:
        x0 = json.loads(a.x0)
    elif a.seed_mm and fam.name == "profile":
        x0 = mm_seed(a.fD, a.f0)
    else:                                   # best published design of the family (each one is one run)
        cands = fam.seeds(a.fD)
        if len(cands) > 1:
            x0 = min(cands, key=lambda x: obj(np.clip(obj.to_u(x), 0, 1)))
        else:
            x0 = cands[0]
    u0 = np.clip(obj.to_u(x0), 0, 1)
    from scipy import optimize
    if a.method == "nm":
        n = len(u0)
        simplex = [u0] + [np.clip(u0 + 0.08 * np.eye(n)[i] * (1 if u0[i] < 0.9 else -1), 0, 1) for i in range(n)]
        res = optimize.minimize(obj, u0, method="Nelder-Mead", bounds=[(0, 1)] * n,
                                options={"maxfev": a.budget, "initial_simplex": np.array(simplex),
                                         "xatol": 2e-3, "fatol": 2e-4})
    else:
        pop = max(4, a.budget // (len(u0) * 6))
        init = np.vstack([u0, np.random.default_rng(1).random((pop * len(u0) - 1, len(u0)))])
        res = optimize.differential_evolution(obj, [(0, 1)] * len(u0), maxiter=10 ** 6, popsize=pop, init=init,
                                              seed=1, polish=False, tol=1e-4,
                                              callback=lambda *_ , **__: obj.n >= a.budget)
    print("best:", json.dumps({k: obj.best[k] for k in ("fom", "eta_mean", "eta_f0", "s11_max_db", "length_lambda", "x")},
                              default=float, indent=1))
    return obj.best


def mm_seed(fD: float, f0: float):
    """Quick global search with the fast mode-matching solver (feedlab.synth) as the FDTD start point."""
    from scipy import optimize

    def c(x):
        try:
            geo = synth.geometry_for(synth.vec_to_profile(x), f0)
            from feedlab import modematch
            lam = wavelength_mm(f0)
            r = modematch.simulate(geo.staircase(lam / 20), [f0], n_modes=10)
            pat = modematch.aperture_pattern(r, 0, f0, n_rho=24, n_phi=24, n_theta=181)
            from feedlab import efficiency
            d, e = efficiency.phase_center_by_efficiency(pat, fD, span_lambda=2.0, step=0.05)
            g = 10 ** (float(r.s11_db[0]) / 20)
            return -e * (1 - g * g)
        except Exception:
            return 1.0
    r = optimize.differential_evolution(c, synth.BOUNDS, maxiter=25, popsize=8, seed=1, polish=False)
    print(f"mode-matching seed: eta {-r.fun:.4f}", flush=True)
    return list(r.x)


if __name__ == "__main__":
    main()
