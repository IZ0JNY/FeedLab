# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Feed Double Groove IZ0JNY on the Channel Master / Andrew Type 243 (2.4 m offset, equivalent f/D 0.69):
confirmation at λ/80 (cylindrical mesh, simulated scaled to 10.368 GHz) at 24.048 and 47.088 GHz, the optimised
Skobelev on the same mesh, and the ablation (same core with the grooves filled in: flat solid face).

    python fdtd/optimize.py --family double_groove --fD 0.6905 --gt-tsky 36.85 --f0 24.048 --cyl --cyl-sim 10.368 \\
        --cpl 24 --budget 150 --tag 243gt --x0 "[...]"
    python fdtd/double_groove_243.py            # λ/80 Double Groove 24.048 + 47.088 GHz, Skobelev 24.048 GHz
    python fdtd/double_groove_243.py ablation   # λ/24: grooves filled in, Skobelev core alone

Writes fdtd/results/double_groove_fD0.69_243gt_fine.json and copies the far fields to
fdtd/results/openems_fD0.69/<name>_<band>GHz_80cpl/.
"""
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import double_groove as dg  # noqa: E402
import fdtd_eval as fe  # noqa: E402
import optimize as op  # noqa: E402

from feedlab import geometry  # noqa: E402
from feedlab.waveguide import wavelength_mm  # noqa: E402

FD_243 = 0.6905
TSKY = 36.85
F_SIM = 10.368
TAG = "double_groove_fD0.69_243gt"
SK_TAG = "skobelev_fD0.69_243gt"
KEYS = ("eta_mean", "gt_eta", "eta_f0", "s11_max_db", "pc_lambda", "pc_mm", "cells", "fdtd_s", "converged",
        "energy_db", "per_freq", "run", "params_mm")


# Ivan 2026-12-08: the rim stands 1.0 mm ahead of both grooves at 47.088 GHz (optimum 0.90 / 0.75 mm, round number
# for the drawing; λ/24 at 47 GHz: G/T-η 79.08 → 79.04 %)
AX_1MM = -1.0 / wavelength_mm(47.088)


def best_x(tag, keys):
    b = json.loads((op.RESULTS / f"{tag}_best.json").read_text())
    x = [b["x"][k] for k in keys]
    if tag == TAG:
        x[keys.index("ax1")] = x[keys.index("ax2")] = AX_1MM
    return x


def dg_feed(x, f):
    """The part to machine: the optimised head plus the circular guide (1 λ) and the base behind it."""
    return dg.build(x, f, L_guide=wavelength_mm(f))


def cfg(cpl, trx=82.0):
    return fe.EvalConfig(fD=FD_243, gt_tsky=TSKY, gt_trx=trx, cells_per_lambda=cpl, cyl=True, n_alpha=32,
                         cyl_sim_ghz=F_SIM, nr_ts=int(12000 * (cpl / 16) * 1.6), timeout_s=12 * 3600)


def run(name, geo, f, cpl, out, trx=82.0):
    r = fe.evaluate(geo, cfg(cpl, trx), label=f"{name} {f:g} GHz λ/{cpl} cyl")
    key = f"{name}_{f:g}GHz_{cpl}cpl"
    out[key] = {k: r[k] for k in KEYS if k in r}
    dst = op.RESULTS / "openems_fD0.69" / key
    dst.mkdir(parents=True, exist_ok=True)
    for fn in ("feed.json", "results.json", "sim.log"):
        shutil.copy(fe.RUNS / r["run"] / fn, dst / fn)
    p = r["per_freq"][len(r["per_freq"]) // 2]
    print(f"{key}: η {r['eta_mean']:.4f}, G/T-η {r['gt_eta']:.4f}, spill {p['spill']:.3f}, taper {p['taper']:.3f}, "
          f"pol {p['pol']:.4f}, S11 max {r['s11_max_db']:.1f} dB, {r['cells'] / 1e6:.1f} M cells", flush=True)
    return r


def main(cpl=80):
    outf = op.RESULTS / f"{TAG}_fine.json"
    out = {}
    x = best_x(TAG, dg.KEYS)
    out["x_lambda"] = dict(zip(dg.KEYS, x))
    for f, trx in ((24.048, 82.0), (47.088, 297.0)):       # NF 1 dB / 3 dB + 0.1 dB line
        run("double_groove", dg_feed(x, f), f, cpl, out, trx)
        outf.write_text(json.dumps(out, indent=1, default=float))
    sk = op.FAMILIES["skobelev"]
    run("skobelev", sk.build(best_x(SK_TAG, sk.keys), 24.048, FD_243), 24.048, cpl, out)
    outf.write_text(json.dumps(out, indent=1, default=float))


def confirm40(which, cpl=80, threads=2):
    """λ/80 confirmation of the λ/40 re-optimisation (tag 243gt40): `dg` at 24.048 + 47.088 GHz, or `skobelev`."""
    outf = op.RESULTS / f"{which}_fD0.69_243gt40_fine.json"
    out = json.loads(outf.read_text()) if outf.exists() else {}
    if which == "skobelev":
        sk = op.FAMILIES["skobelev"]
        x = best_x(SK_TAG + "40", sk.keys)
        out["x_lambda"] = dict(zip(sk.keys, x))
        jobs = [("skobelev40", sk.build(x, 24.048, FD_243), 24.048, 82.0)]
    else:
        x = best_x(TAG + "40", dg.KEYS)
        x[dg.KEYS.index("ax1")] = x[dg.KEYS.index("ax2")] = AX_1MM
        out["x_lambda"] = dict(zip(dg.KEYS, x))
        jobs = [("dual_groove40", dg_feed(x, f), f, trx) for f, trx in ((24.048, 82.0), (47.088, 297.0))]
    for name, geo, f, trx in jobs:
        c = cfg(cpl, trx)
        c.threads = threads
        r = fe.evaluate(geo, c, label=f"{name} {f:g} GHz λ/{cpl} cyl")
        key = f"{name}_{f:g}GHz_{cpl}cpl"
        out[key] = {k: r[k] for k in KEYS if k in r}
        dst = op.RESULTS / "openems_fD0.69" / key
        dst.mkdir(parents=True, exist_ok=True)
        for fn in ("feed.json", "results.json", "sim.log"):
            shutil.copy(fe.RUNS / r["run"] / fn, dst / fn)
        p = r["per_freq"][len(r["per_freq"]) // 2]
        print(f"{key}: η {r['eta_mean']:.4f}, G/T-η {r['gt_eta']:.4f}, spill {p['spill']:.3f}, "
              f"pol {p['pol']:.4f}, S11 max {r['s11_max_db']:.1f} dB", flush=True)
        outf.write_text(json.dumps(out, indent=1, default=float))


def ablation(cpl=24):
    """Same core, grooves filled in (flat solid face around the rim) — what the two grooves bring."""
    out = {}
    x = best_x(TAG, dg.KEYS)
    f = 24.048
    lam = wavelength_mm(f)
    g = dg.build(x, f)
    p = g.params
    poly = np.array(g.polygons[0])
    z_ap = lam + p["Lp"] + p["Lc"]
    # metal outside the cone: everything at r > Rap up to z_ap (grooves and lips removed)
    R, Rap = g.outer_radius, p["Dap"] / 2
    flat = [(r, z) for r, z in poly.tolist() if r <= Rap + 1e-9] + [(R, z_ap), (R, 0.0)]
    clean = [flat[0]]
    for q in flat[1:]:
        if abs(q[0] - clean[-1][0]) > 1e-9 or abs(q[1] - clean[-1][1]) > 1e-9:
            clean.append(q)
    gf = geometry.FeedGeometry("double_groove", f, dict(p), g.profile, [np.array(clean)], z_ap, Rap, g.r_input, R, [])
    for name, geo in (("grooves_filled", gf), ("double_groove", g)):
        r = fe.evaluate(geo, cfg(cpl), label=f"ablation {name}")
        q = r["per_freq"][1]
        out[name] = {k: r[k] for k in KEYS if k in r}
        print(f"{name}: η {r['eta_mean']:.4f}, G/T-η {r['gt_eta']:.4f}, spill {q['spill']:.3f}, taper {q['taper']:.3f}, "
              f"S11 {r['s11_max_db']:.1f}", flush=True)
    (op.RESULTS / f"{TAG}_ablation.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1:2] == ["ablation"]:
        ablation()
    elif sys.argv[1:2] == ["confirm40"]:                # confirm40 dg|skobelev
        confirm40(sys.argv[2])
    else:
        main()
