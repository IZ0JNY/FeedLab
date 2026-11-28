# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Axial Corrugated optimised for prime focus f/D 0.4 (3 m) re-simulated on the cylindrical mesh (bor_cyl_sim.py) at
very fine resolution, each band with its own geometry (walls ≥ 1 mm):

    python fdtd/corrugated_fine.py                     # check λ/24 (vs 3D λ/24), 10.368 GHz λ/150, 24.048 GHz λ/80

Writes fdtd/results/axial_corrugated_fD0.40_3m_fine.json and copies the far fields to
fdtd/results/openems_fD0.40/axial_corrugated_<band>_<cpl>cpl/ (used by export_feedlab.py --sub).
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fdtd_eval as fe  # noqa: E402
import optimize as op  # noqa: E402

from feedlab.waveguide import wavelength_mm  # noqa: E402

CASES = [(10.368, 24), (10.368, 150), (24.048, 80)]


def main(argv=None):
    cases = CASES if not argv else [tuple(map(float, c.split(":"))) for c in argv]
    fam = op.FAMILIES["axial_corrugated"]
    conf = json.loads((op.RESULTS / "axial_corrugated_fD0.40_3m_confirm.json").read_text())["best"]
    x = [conf["x"][k] for k in fam.keys]
    outf = op.RESULTS / "axial_corrugated_fD0.40_3m_fine.json"
    out = json.loads(outf.read_text()) if outf.exists() else {"x_lambda": conf["x"], "ref_3d_24cpl": {
        k: conf[k] for k in ("eta_mean", "eta_f0", "s11_max_db", "pc_lambda")}}
    for f, cpl in cases:
        cpl = int(cpl)
        geo = fam.build(x, f, 0.4)
        cfg = fe.EvalConfig(fD=0.4, cells_per_lambda=cpl, dish_diam_lambda=3000 / wavelength_mm(f), cyl=True,
                            n_alpha=32, nr_ts=int(12000 * (cpl / 16) * 1.6), timeout_s=12 * 3600)
        r = fe.evaluate(geo, cfg, label=f"axial_corrugated fD0.40 {f:g} GHz λ/{cpl} cyl")
        key = f"{f:g}GHz_{cpl}cpl"
        out[key] = {k: r[k] for k in ("eta_mean", "eta_f0", "s11_max_db", "pc_lambda", "pc_mm", "cells", "fdtd_s",
                                      "converged", "energy_db", "per_freq", "run", "params_mm")}
        dst = op.RESULTS / "openems_fD0.40" / f"axial_corrugated_{f:g}GHz_{cpl}cpl"
        dst.mkdir(parents=True, exist_ok=True)
        for fn in ("feed.json", "results.json", "sim.log"):
            shutil.copy(fe.RUNS / r["run"] / fn, dst / fn)
        outf.write_text(json.dumps(out, indent=1, default=float))
        print(f"{key}: η {r['eta_mean']:.4f} (f0 {r['eta_f0']:.4f}), S11 max {r['s11_max_db']:.1f} dB, "
              f"{r['cells'] / 1e6:.1f} M cells, {r['fdtd_s'] / 60:.0f} min", flush=True)
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
