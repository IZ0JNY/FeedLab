# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""One openEMS evaluation of a feed geometry, with a disk cache, and the illuminator figure of merit.

Figure of merit (FOM) for a dish of given (prime or offset-equivalent) f/D:
    eta_ill(f) = spillover x taper x phase x cross-pol  (Kildal/W1GHZ, feedlab.efficiency)
                 with the feed at ONE phase centre, found at f0 and kept for the whole band
    eta(f)     = eta_ill(f) x (1 - |S11(f)|^2)
    FOM        = mean of eta(f) over the far-field frequencies (default f0*(1-b), f0, f0*(1+b))
                 minus penalties (S11 above the limit, length above the limit).
Everything is computed from the openEMS far field (NF2FF) of feedlab.openems_sim; nothing from the fast models.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from feedlab import deep_analysis, efficiency, openems_sim
from feedlab.waveguide import wavelength_mm

RUNS = Path(os.environ.get("FDTD_RUNS", Path(__file__).resolve().parent / "runs"))
PY = os.environ.get("OPENEMS_PYTHON", "/opt/openEMS/venv/bin/python")


@dataclass
class EvalConfig:
    fD: float = 0.6                    # prime-focus or offset-equivalent f/D of the dish
    band: float = 0.02                 # far field at f0*(1-band), f0, f0*(1+band)
    exc_band: float = 0.10             # excitation f0*(1 +/- exc_band): a short pulse, ~4x fewer timesteps
    min_cell_frac: float = 0.3         # merge mesh lines closer than 0.3 cell (small cells shrink the time step)
    cells_per_lambda: int = 16         # 16 for search (-1.5 % bias vs 26), 24+ to confirm
    end_db: float = 30.0
    nr_ts: int = 40000                 # typical runs stop at 10-16k steps; resonant designs would run to 100k
    s11_max_db: float = -20.0          # penalty above this, anywhere in f0*(1 +/- band)
    max_len_lambda: float = 12.0       # penalty above this feed length
    dish_diam_lambda: float = 0.0      # prime focus: dish Ø in λ0 -> central blocking by the feed Ø (0 = no blocking)
    pad_lambda: float = 0.4
    cyl: bool = False                  # BOR feeds: cylindrical mesh (fdtd/bor_cyl_sim.py), fine r/z, n_alpha lines in α
    n_alpha: int = 32
    # --cyl: simulate the geometry scaled to this frequency (PEC: exact), results scaled back. The cylindrical
    # script loses accuracy at high bands (axial corrugated f/D 0.75, λ/24: 81.5 % at 10.368, 81.7 % at 24.048,
    # 79.2 % at 35, 74.6 % at 47.088 GHz, while 3D λ/20 gives 81.9 / 81.7 % at 24 / 47 GHz and the 47 GHz
    # geometry scaled to 24.048 GHz gives 82.1 %). 0 = simulate at the band itself.
    cyl_sim_ghz: float = 0.0
    # low-noise FOM (EME, offset dish): eta x T_ref / T_sys, i.e. G/T expressed as an efficiency (0 = plain eta).
    # T_ant = spill T_sky + (1 - spill)(f_g T_ground + (1 - f_g) T_sky) (FeedLab offset model, f_g = 0.25),
    # T_sys = T_ant + t_rx (LNA + line); T_ref = T_sys at spillover 0.92. gt_tsky = sky temperature, K
    gt_tsky: float = 0.0
    gt_trx: float = 82.0               # NF 1 dB (75 K) + 0.1 dB line (7 K): 24 GHz EME station
    threads: int = 0
    timeout_s: float = 3 * 3600


def _is_rect(geo) -> bool:
    return not hasattr(geo, "polygons")


def _rect_payload(geo) -> dict:
    """geometry of a RectHornGeometry for fdtd/rect_horn_sim.py"""
    return {"kind": geo.kind, "f0_ghz": float(geo.f_ghz),
            "params": {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in geo.params.items()}}


def _key(geo, cfg: EvalConfig) -> str:
    if _is_rect(geo):
        g = _rect_payload(geo)
        s = json.dumps({"rect": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in g["params"].items()},
                        "f0": g["f0_ghz"], "sim": [cfg.band, cfg.cells_per_lambda, cfg.end_db, cfg.pad_lambda,
                                                   cfg.exc_band, cfg.min_cell_frac]}, sort_keys=True)
        return "r" + hashlib.sha1(s.encode()).hexdigest()[:15]
    g = openems_sim.geometry_payload(geo)
    s = json.dumps({"polys": g["polys"], "r_in": g["r_input"], "f0": g["f0_ghz"],
                    "sim": [cfg.band, cfg.cells_per_lambda, cfg.end_db, cfg.pad_lambda]
                    + ([cfg.exc_band, cfg.min_cell_frac] if (cfg.exc_band, cfg.min_cell_frac) != (0.0, 0.0) else [])
                    + (["cyl", cfg.n_alpha] if cfg.cyl else [])
                    + (["fsim", round(cfg.cyl_sim_ghz, 6)] if cfg.cyl and cfg.cyl_sim_ghz else [])}, sort_keys=True)
    return hashlib.sha1(s.encode()).hexdigest()[:16]


def run_openems(geo, cfg: EvalConfig, label: str = "") -> Path:
    """Simulate (or reuse the cached run) and return the folder with results.json."""
    d = RUNS / _key(geo, cfg)
    res = d / "results.json"
    if res.exists():
        return d
    f0 = geo.f_ghz
    eb = max(cfg.exc_band, cfg.band)
    # the mesh rule of the script is "cells per wavelength at f_hi": keep the cell = λ0 / cells_per_lambda
    cpl = int(round(cfg.cells_per_lambda * (1 + eb)))
    dc = openems_sim.DeepConfig(f_lo=f0 * (1 - eb), f_hi=f0 * (1 + eb), cells_per_lambda=cpl,
                                ff_freqs=[f0 * (1 - cfg.band), f0, f0 * (1 + cfg.band)],
                                min_cell_frac=cfg.min_cell_frac,
                                end_db=cfg.end_db, nr_ts=cfg.nr_ts, n_freq=int(round(20 * eb / 0.01)) + 1, theta_step=1.0, sphere=False, pad_lambda=cfg.pad_lambda,
                                threads=cfg.threads, label=label or geo.kind)
    if _is_rect(geo):
        d.mkdir(parents=True, exist_ok=True)
        (d / "feed.json").write_text(json.dumps({"format": "feedlab-openems-config", "version": 2,
                                                 "geometry": _rect_payload(geo), "config": asdict(dc.resolved(f0))}, indent=1))
        cmd = [PY, "-u", str(Path(__file__).resolve().parent / "rect_horn_sim.py"), str(d)]
    elif cfg.cyl:
        openems_sim.make_deep_script(geo, d, dc, name="sim_cartesian.py")         # writes feed.json
        fj = json.loads((d / "feed.json").read_text())
        fj["config"]["n_alpha"] = cfg.n_alpha
        if cfg.cyl_sim_ghz:
            _scale_feed(fj, f0 / cfg.cyl_sim_ghz)
        (d / "feed.json").write_text(json.dumps(fj, indent=1))
        cmd = [PY, "-u", str(Path(__file__).resolve().parent / "bor_cyl_sim.py"), str(d)]
    else:
        script = openems_sim.make_deep_script(geo, d, dc, name="sim.py")
        cmd = [PY, "-u", str(script)]
    with open(d / "sim.log", "w") as fh:
        p = subprocess.run(cmd, cwd=str(d), stdout=fh, stderr=subprocess.STDOUT, timeout=cfg.timeout_s)
    if p.returncode != 0 or not res.exists():
        raise RuntimeError(f"openEMS failed, see {d / 'sim.log'}")
    if cfg.cyl and cfg.cyl_sim_ghz:
        _unscale_results(d, f0 / cfg.cyl_sim_ghz)
    # the raw field data is large and not needed after the far field: keep only json + log
    import shutil
    shutil.rmtree(d / "sim_data", ignore_errors=True)
    return d


def _scale_feed(fj: dict, s: float) -> None:
    """feed.json of a cylindrical run: lengths × s, frequencies / s (same problem in λ)."""
    g, c = fj["geometry"], fj["config"]
    g["polys"] = [[[v * s for v in row] for row in p] for p in g["polys"]]
    for k in ("r_input", "z_aperture", "outer_radius", "r_aperture"):
        g[k] = g[k] * s
    g["f0_ghz"] = g["f0_ghz"] / s
    for k in ("f_lo", "f_hi"):
        c[k] = c[k] / s
    c["ff_freqs"] = [f / s for f in c["ff_freqs"]]
    c["scaled_from"] = {"factor": s, "note": "geometry × factor, frequencies / factor; results.json scaled back"}


def _unscale_results(d: Path, s: float) -> None:
    """Back to the real band: frequencies × s, mesh lengths / s; geometry and meta from the real-band feed."""
    r = json.loads((d / "results.json").read_text())
    r["freq_ghz"] = [f * s for f in r["freq_ghz"]]
    for ff in r["ff"]:
        ff["f_ghz"] = ff["f_ghz"] * s
    c = r["config"]
    for k in ("f_lo", "f_hi"):
        c[k] = c[k] * s
    c["ff_freqs"] = [f * s for f in c["ff_freqs"]]
    m = r.get("mesh") or {}
    for k in ("res_mm", "r_nf"):
        if k in m:
            m[k] = m[k] / s
    if "z_nf" in m:
        m["z_nf"] = [z / s for z in m["z_nf"]]
    for k in ("geometry", "meta"):
        if k in r and isinstance(r[k], dict):
            if "f0_ghz" in r[k]:
                r[k]["f0_ghz"] = r[k]["f0_ghz"] * s
    if "geometry" in r and "polys" in r["geometry"]:
        g = r["geometry"]
        g["polys"] = [[[v / s for v in row] for row in p] for p in g["polys"]]
        for k in ("r_input", "z_aperture", "outer_radius", "r_aperture"):
            if k in g:
                g[k] = g[k] / s
    r["sim_scaled"] = {"factor": s, "f_sim_ghz": r["meta"]["f0_ghz"] / s, "note": "simulated scaled, PEC exact"}
    (d / "results.json").write_text(json.dumps(r))


def energy_decay_db(folder: Path) -> float:
    """Last energy level openEMS printed (dB below the peak); nan if unknown."""
    import re
    try:
        m = re.findall(r"\(-\s*([0-9.]+)dB\)", (folder / "sim.log").read_text(errors="replace"))
        return -float(m[-1]) if m else float("nan")
    except OSError:
        return float("nan")


def figure_of_merit(folder: Path, cfg: EvalConfig, length_mm: float | None = None, block_mm: float = 0.0) -> dict:
    r = deep_analysis.load(folder / "results.json")
    f0 = r.f0
    lam0 = wavelength_mm(f0)
    p0 = r.ff_at(f0).pattern()
    pc = deep_analysis.phase_center(p0, cfg.fD, lam0)
    freq = np.asarray(r.freq_ghz)
    s11 = np.asarray(r.s11)
    per = []
    # prime focus: the feed's outer Ø shadows the centre of the dish (struts not included)
    blk = block_mm / (cfg.dish_diam_lambda * lam0) if cfg.dish_diam_lambda > 0 and block_mm > 0 else 0.0
    for ff in r.ff:
        lam = wavelength_mm(ff.f_ghz)
        # same physical phase-centre position at every frequency
        e = efficiency.dish_efficiency(ff.pattern().shifted(pc["d_mm"] / lam), cfg.fD, blk)
        g = abs(np.interp(ff.f_ghz, freq, s11.real) + 1j * np.interp(ff.f_ghz, freq, s11.imag))
        per.append({"f_ghz": ff.f_ghz, "eta_ill": e.total, "spill": e.spillover, "taper": e.illumination,
                    "phase": e.phase, "pol": e.polarization, "block": e.blockage, "edge_taper_db": e.edge_taper_db,
                    "s11_db": 20 * math.log10(g + 1e-12), "eta": e.total * (1 - g * g)})
    inb = (freq >= f0 * (1 - cfg.band) - 1e-9) & (freq <= f0 * (1 + cfg.band) + 1e-9)
    s11_db_max = float(20 * np.log10(np.abs(s11[inb] if inb.any() else s11).max() + 1e-12))
    fom = float(np.mean([x["eta"] for x in per]))
    gt = None
    if cfg.gt_tsky > 0:
        def tsys(sp):
            return sp * cfg.gt_tsky + (1 - sp) * (0.25 * 290.0 + 0.75 * cfg.gt_tsky) + cfg.gt_trx
        for x in per:
            x["t_sys"] = tsys(x["spill"])
            x["eta_gt"] = x["eta"] * tsys(0.92) / x["t_sys"]
        gt = float(np.mean([x["eta_gt"] for x in per]))
        fom = gt
    pen = 0.0
    if s11_db_max > cfg.s11_max_db:
        pen += 0.01 * (s11_db_max - cfg.s11_max_db)
    if length_mm is not None and length_mm / lam0 > cfg.max_len_lambda:
        pen += 0.01 * (length_mm / lam0 - cfg.max_len_lambda)
    # a run stopped by the timestep limit with the energy still high (trapped/closed cavity, instability) gives
    # meaningless far fields: rejected
    edb = energy_decay_db(folder)
    converged = not (np.isfinite(edb) and edb > -(cfg.end_db - 8))
    if not converged:
        pen += 1.0
    i0 = int(np.argmin([abs(x["f_ghz"] - f0) for x in per]))
    return {"fom": fom - pen, "energy_db": edb, "converged": converged, "gt_eta": gt,
            "eta_mean": float(np.mean([x["eta"] for x in per])), "penalty": pen, "eta_f0": per[i0]["eta"], "per_freq": per,
            "pc_mm": pc["d_mm"], "pc_lambda": pc["d_mm"] / lam0, "s11_max_db": s11_db_max,
            "cells": r.mesh.get("cells"), "fdtd_s": r.timing.get("fdtd_s")}


def evaluate(geo, cfg: EvalConfig, label: str = "", log: Path | None = None) -> dict:
    t0 = time.time()
    d = run_openems(geo, cfg, label)
    out = figure_of_merit(d, cfg, geo.length, geo.blockage_diameter())
    out.update({"run": d.name, "label": label, "kind": geo.kind, "f0_ghz": geo.f_ghz, "fD": cfg.fD,
                "length_lambda": geo.length / wavelength_mm(geo.f_ghz),
                "block_diam_lambda": geo.blockage_diameter() / wavelength_mm(geo.f_ghz), "dish_diam_lambda": cfg.dish_diam_lambda,
                "params_mm": {k: v for k, v in geo.params.items() if isinstance(v, (int, float))},
                "wall_s": time.time() - t0})
    if log:
        with open(log, "a") as fh:
            fh.write(json.dumps(out) + "\n")
    return out
