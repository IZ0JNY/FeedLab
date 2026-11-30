# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Axial Corrugated for the Channel Master / Andrew Type 243 (2.4 m offset, f ≈ 1440 mm, equivalent f/D 0.69),
designed under-illuminated for low noise at equivalent f/D 0.75 (search on the cylindrical mesh at λ/24, 24.048 GHz,
quotes in λ), confirmed at λ/80 on the cylindrical mesh for 24.048 and 47.088 GHz (each band with its own geometry, walls ≥ 1 mm,
simulated scaled to 10.368 GHz):

    python fdtd/optimize.py --family axial_corrugated --fD 0.75 --f0 24.048 --cyl --cpl 24 --budget 130 --tag 243cyl \\
        --x0 "<axial_corrugated_fD0.60 best>"
    python fdtd/corrugated_243.py                       # λ/80 at 24.048 and 47.088 GHz
    python fdtd/corrugated_243.py cnc47                 # 47 GHz with slot ≥ 1 mm and tooth ≥ 0.8 mm
    python fdtd/corrugated_243.py p4                    # variant with pitch λ/4, offset f/D 0.7 (equivalent 0.78)

Writes fdtd/results/axial_corrugated_fD0.75_243cyl_fine.json (η at the design f/D 0.75 and on the 243, f/D 0.69)
and copies the far fields to fdtd/results/openems_fD0.75/axial_corrugated_<band>GHz_80cpl/ (export_feedlab.py --sub).
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fdtd_eval as fe  # noqa: E402
import optimize as op  # noqa: E402

FD_DESIGN = 0.75
FD_243 = 0.6905          # feedlab.dishes: Type 243, opening 79.6° (f 1440 mm, lower rim on the axis)
TAG = "axial_corrugated_fD0.75_243cyl"
CASES = [(24.048, 80), (47.088, 80)]
F_SIM = 10.368           # the cylindrical script is simulated at 10.368 GHz with the band geometry scaled (exact for PEC):
                         # at 47 GHz directly it loses ~7 points (see fdtd_eval.EvalConfig.cyl_sim_ghz)
KEYS = ("eta_mean", "eta_f0", "s11_max_db", "pc_lambda", "pc_mm", "cells", "fdtd_s", "converged", "energy_db",
        "per_freq", "run", "params_mm")


# variants: name -> (family, design equivalent f/D, result tag, far-field folder prefix)
VARIANTS = {"p032": ("axial_corrugated", 0.75, TAG, "axial_corrugated"),
            # pitch fixed λ/4, offset f/D 0.7 (= equivalent 0.78), Ivan 2026-11-29
            "p4": ("axial_corrugated_p4", 0.78, "axial_corrugated_p4_fD0.78_243p4", "axial_corrugated_p4"),
            # 47 GHz only, lathe-friendly: slot ≥ 1.0 mm, tooth ≥ 0.8 mm, offset f/D 0.7 (Ivan 2026-11-29)
            "cnc47": ("axial_corrugated_cnc47", 0.78, "axial_corrugated_cnc47_fD0.78_243", "axial_corrugated_cnc47")}


def main(argv=None, variant="p032"):
    global FD_DESIGN, TAG
    family, FD_DESIGN, TAG, prefix = VARIANTS[variant]
    cases = CASES if not argv else [tuple(map(float, c.split(":"))) for c in argv]
    fam = op.FAMILIES[family]
    best = json.loads((op.RESULTS / f"{TAG}_best.json").read_text())
    x = [best["x"][k] for k in fam.keys]
    outf = op.RESULTS / f"{TAG}_fine.json"
    out = json.loads(outf.read_text()) if outf.exists() else {
        "x_lambda": best["x"], "fD_design": FD_DESIGN, "fD_243": FD_243,
        "search_24cpl_cyl": {k: best[k] for k in ("eta_mean", "eta_f0", "s11_max_db") if k in best}}
    for f, cpl in cases:
        cpl = int(cpl)
        geo = fam.build(x, f, FD_DESIGN)
        res = {}
        for name, fD in (("design", FD_DESIGN), ("andrew243", FD_243)):
            cfg = fe.EvalConfig(fD=fD, cells_per_lambda=cpl, cyl=True, n_alpha=32, cyl_sim_ghz=F_SIM,
                                nr_ts=int(12000 * (cpl / 16) * 1.6), timeout_s=12 * 3600)
            r = fe.evaluate(geo, cfg, label=f"axial_corrugated fD{FD_DESIGN} {f:g} GHz λ/{cpl} cyl")
            res[name] = {k: r[k] for k in KEYS if k in r}
        key = f"{f:g}GHz_{cpl}cpl"
        out[key] = res
        dst = op.RESULTS / f"openems_fD{FD_DESIGN:.2f}" / f"{prefix}_{f:g}GHz_{cpl}cpl"
        dst.mkdir(parents=True, exist_ok=True)
        for fn in ("feed.json", "results.json", "sim.log"):
            shutil.copy(fe.RUNS / res["design"]["run"] / fn, dst / fn)
        outf.write_text(json.dumps(out, indent=1, default=float))
        d, a = res["design"], res["andrew243"]
        print(f"{key}: η f/D {FD_DESIGN} {d['eta_mean']:.4f}, η 243 {a['eta_mean']:.4f}, S11 max {d['s11_max_db']:.1f} dB, "
              f"{d['cells'] / 1e6:.1f} M cells, {d['fdtd_s'] / 60:.0f} min", flush=True)
    return out


def reference(f=24.048, cpl=80):
    """The f/D 0.6 optimum (axial_corrugated_fD0.60_best.json, full illumination of the 243) on the same mesh, for
    the noise comparison: far field to fdtd/results/openems_fD0.60/axial_corrugated_<band>GHz_<cpl>cpl/."""
    fam = op.FAMILIES["axial_corrugated"]
    best = json.loads((op.RESULTS / "axial_corrugated_fD0.60_best.json").read_text())
    geo = fam.build([best["x"][k] for k in fam.keys], f, 0.6)
    cfg = fe.EvalConfig(fD=FD_243, cells_per_lambda=cpl, cyl=True, n_alpha=32, cyl_sim_ghz=F_SIM,
                        nr_ts=int(12000 * (cpl / 16) * 1.6), timeout_s=12 * 3600)
    r = fe.evaluate(geo, cfg, label=f"axial_corrugated fD0.60 {f:g} GHz λ/{cpl} cyl (243 ref)")
    dst = op.RESULTS / "openems_fD0.60" / f"axial_corrugated_{f:g}GHz_{cpl}cpl"
    dst.mkdir(parents=True, exist_ok=True)
    for fn in ("feed.json", "results.json", "sim.log"):
        shutil.copy(fe.RUNS / r["run"] / fn, dst / fn)
    print(f"ref f/D 0.60 on the 243: η {r['eta_mean']:.4f}, S11 max {r['s11_max_db']:.1f} dB", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["ref"]:
        reference()
    elif args[:1] == ["p4"]:
        main(args[1:], "p4")
    elif args[:1] == ["cnc47"]:
        main(args[1:] or ["47.088:80"], "cnc47")
    else:
        main(args)
