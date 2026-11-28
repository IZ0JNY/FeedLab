# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""openEMS run of a body-of-revolution feed on a CYLINDRICAL mesh (r, α, z): fine in r and z, few lines in α.

    /opt/openEMS/venv/bin/python -u fdtd/bor_cyl_sim.py <run folder>       (reads <run folder>/feed.json)

Same feed.json (geometry payload of feedlab.openems_sim) and same results.json as the Cartesian script, so fdtd_eval,
deep_analysis and the charts read it unchanged. Why: a BOR feed excited in TE11 has fields ∝ cos α / sin α (m = 1),
so α needs only a few dozen lines while r and z can go to λ/100-λ/150 (the Cartesian 3D mesh at λ/150 would need
~2.6 G cells for an f/D 0.4 corrugated horn; here it is ~20 M).

Far field: the built-in NF2FF integrates the dumped surface fields on the mesh points; with 32 α lines on a cylinder
of radius > λ the phase term e^{jk r̂·r'} is undersampled. So the E/H frequency-domain fields are dumped on the
NF2FF surface (cylinder r = R_nf + top disc z = Z_nf), their α dependence is rebuilt from the Fourier series of the
α samples (exact for m = 0…N/2-1), and the radiation integrals are done here on a fine α grid (Love's equivalence,
J = n×H, M = −n×E). Phase reference: the aperture plane, as in the Cartesian script.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
CFG = json.load(open(os.path.join(HERE, "feed.json")))
G, C = CFG["geometry"], CFG["config"]
T_START = time.time()
SGN = 1.0                                  # openEMS phasors: radiation integral e^{+jk r̂·r'} (checked vs the 3D NF2FF)


def _l(a):
    a = np.asarray(a, dtype=float)
    m = float(np.nanmax(np.abs(a))) if a.size else 0.0
    if not np.isfinite(m) or m == 0.0:
        return a.tolist()
    return a.round(int(8 - np.floor(np.log10(m)))).tolist()


def build():
    from CSXCAD import ContinuousStructure
    from CSXCAD.CSRectGrid import CoordinateSystem
    from openEMS import openEMS
    from openEMS.physical_constants import C0

    unit = 1e-3
    f0, f_lo, f_hi = G["f0_ghz"] * 1e9, C["f_lo"] * 1e9, C["f_hi"] * 1e9
    POLYS, R_IN, Z_AP, R_MAX = G["polys"], G["r_input"], G["z_aperture"], G["outer_radius"]
    lam0 = C0 / f0 / unit
    res = C0 / f_hi / unit / C["cells_per_lambda"]
    n_a = int(C.get("n_alpha") or 32)

    kw = {}
    if C.get("multigrid"):
        kw["MultiGrid"] = C["multigrid"]
    FDTD = openEMS(NrTS=int(C["nr_ts"]), EndCriteria=10 ** (-C["end_db"] / 10.0), CoordSystem=1, **kw)
    FDTD.SetGaussExcite(0.5 * (f_lo + f_hi), 0.5 * (f_hi - f_lo))
    FDTD.SetBoundaryCond(["PEC", "PML_8", "PEC", "PEC", "PML_8", "PML_8"])     # α closed: its BCs are unused
    CSX = ContinuousStructure(CoordSystem=1)
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(unit)

    pad = C["pad_lambda"] * lam0 + 10 * res
    z_back = -max(lam0, 3 * R_IN)
    w_in = max(1.0, 2.0 * res)
    dmin = float(C.get("min_cell_frac") or 0.0) * res

    def merge(lines, keep=()):
        out = []
        for v in sorted(set(lines)):
            if out and v - out[-1] < dmin:
                if v in keep:
                    out[-1] = v
                continue
            out.append(v)
        return out

    rl = merge([0.0, R_IN, R_IN + w_in, R_MAX + pad] + [float(r) for p in POLYS for r in p[0]], keep=(0.0, R_IN))
    mesh.SetLines("r", rl)
    mesh.SmoothMeshLines("r", res, ratio=1.4)
    mesh.SetLines("a", np.linspace(-np.pi, np.pi, n_a + 1))
    zl = merge([z_back, Z_AP + pad] + [float(z) for p in POLYS for z in p[1]], keep=(z_back,))
    mesh.SetLines("z", zl)
    mesh.SmoothMeshLines("z", res, ratio=1.4)
    r_lines, a_lines, z_lines = mesh.GetLines("r"), mesh.GetLines("a"), mesh.GetLines("z")

    metal = CSX.AddMetal("feed")
    polys = [[[R_IN + w_in, R_IN + w_in, R_IN, R_IN], [z_back, 0.0, 0.0, z_back]]] + [list(map(list, p)) for p in POLYS]
    for p in polys:
        prim = metal.AddRotPoly(points=np.array(p), norm_dir="x", elevation=0, rot_axis="z", angle=[0, 2 * np.pi],
                                priority=10)
        prim.SetCoordinateSystem(CoordinateSystem.CARTESIAN)     # (x, z) profile turned about z

    port = FDTD.AddCircWaveGuidePort(0, [0, a_lines[0], z_lines[10]], [R_IN, a_lines[-1], z_lines[10] + 0.25 * lam0],
                                     "z", R_IN * unit, C["port_mode"], 0, 1)

    # NF2FF surface: cylinder at r_nf from z_nf0 to z_nf1 and the top disc at z_nf1; bottom annulus skipped
    # (the input guide goes through it), as the Cartesian script skips z_min
    i_r = len(r_lines) - 11
    r_nf, z0, z1 = r_lines[i_r], z_lines[10], z_lines[-11]
    ffreqs = [f * 1e9 for f in C["ff_freqs"]]
    for name, dt in (("nfE", 10), ("nfH", 11)):
        d = CSX.AddDump(name, dump_type=dt, dump_mode=2, file_type=1, frequency=ffreqs)
        d.AddBox([r_nf, a_lines[0], z0], [r_nf, a_lines[-1], z1])
        d2 = CSX.AddDump(name + "top", dump_type=dt, dump_mode=2, file_type=1, frequency=ffreqs)
        d2.AddBox([0, a_lines[0], z1], [r_nf, a_lines[-1], z1])
    info = dict(nr=len(r_lines), na=len(a_lines), nz=len(z_lines), cells=len(r_lines) * len(a_lines) * len(z_lines),
                res_mm=res, r_nf=float(r_nf), z_nf=[float(z0), float(z1)], coords="cylindrical")
    return dict(FDTD=FDTD, CSX=CSX, port=port, unit=unit, info=info, Z_AP=Z_AP, ffreqs=ffreqs)


# ------------------------------------------------------------------ dumps and far field
def read_fd(path, n_freq):
    """openEMS HDF5 frequency-domain dump -> mesh (r, a, z) in metres and list of complex fields
    [3, nz, nr, na] (components r, α, z; α last). The file stores f<i> as [3, r, α, z] (d_order NXYZ)."""
    import h5py
    with h5py.File(path, "r") as h:
        g = {k: np.asarray(v) for k, v in h["Mesh"].items()}
        r, a, z = g["rho"], g["alpha"], g["z"]               # metres (the dump applies the mesh scaling)
        fd = h["FieldData"]["FD"]
        out = []
        for i in range(n_freq):
            d = fd[f"f{i}"] if f"f{i}" in fd else None
            F = np.asarray(d) if d is not None else np.asarray(fd[f"f{i}_real"]) + 1j * np.asarray(fd[f"f{i}_imag"])
            if F.dtype.names:                                     # compound (r, i)
                F = F[F.dtype.names[0]] + 1j * F[F.dtype.names[1]]
            out.append(np.transpose(F, (0, 3, 1, 2)))
    return r, a, z, out


def _to_fine(F, a, n_fine):
    """F[..., na] sampled on the α lines a (first = −π, last = +π duplicate) -> F on a fine grid via its Fourier
    series (all harmonics the samples carry)."""
    na = len(a) - 1 if abs(a[-1] - a[0] - 2 * np.pi) < 1e-6 else len(a)
    S = np.fft.fft(F[..., :na], axis=-1) / na
    m = np.fft.fftfreq(na, 1.0 / na)
    af = np.linspace(-np.pi, np.pi, n_fine, endpoint=False)
    ph = np.exp(1j * np.outer(m, af - a[0]))              # [na, n_fine]
    return af, np.tensordot(S, ph, axes=([-1], [0]))


def far_field(sim_path, info, unit, f_list, theta_deg, phi_deg, z_ref, n_fine=360):
    """E_θ, E_φ [n_f][n_θ, n_φ] (relative units, phase reference z = z_ref) by Love's equivalence on the dumped
    cylinder + top disc."""
    from openEMS.physical_constants import C0, Z0
    th = np.radians(theta_deg)[:, None, None]
    ph = np.radians(phi_deg)[None, :, None]
    out_t, out_p = [], []
    surf = []
    for name, normal in (("", "r"), ("top", "z")):
        rE, aE, zE, Es = read_fd(os.path.join(sim_path, f"nfE{name}.h5"), len(f_list))
        _, _, _, Hs = read_fd(os.path.join(sim_path, f"nfH{name}.h5"), len(f_list))
        surf.append((normal, rE, aE, zE, Es, Hs))
    for i, f in enumerate(f_list):
        k = 2 * np.pi * f / C0
        N = [0j, 0j, 0j]
        L = [0j, 0j, 0j]
        Nx = Ny = Nz = Lx = Ly = Lz = 0
        for normal, r, a, z, Es, Hs in surf:
            E, H = Es[i], Hs[i]                                   # [3, nz, nr, na]
            af, Ef = _to_fine(E, a, n_fine)                     # [3, nz, nr, nfine]
            _, Hf = _to_fine(H, a, n_fine)
            ca, sa = np.cos(af), np.sin(af)
            # cylindrical -> Cartesian components on the fine α grid
            def cart(F):
                Fr, Fa, Fz = F[0], F[1], F[2]                     # each [nz, nr, nfine]
                return Fr * ca - Fa * sa, Fr * sa + Fa * ca, Fz
            Ex, Ey, Ezc = cart(Ef)
            Hx, Hy, Hzc = cart(Hf)
            R = r[None, :, None]
            Z = z[:, None, None]
            X, Y = R * ca, R * sa
            if normal == "r":                                     # n = r̂ = (cos α, sin α, 0)
                nx, ny, nz_ = ca, sa, 0.0
                w = (np.gradient(z) if len(z) > 1 else np.ones(1))[:, None, None] * R * (2 * np.pi / n_fine)
            else:                                                 # n = ẑ
                nx, ny, nz_ = 0.0, 0.0, 1.0
                dr = np.gradient(r) if len(r) > 1 else np.ones(1)
                w = np.ones((1, 1, 1)) * (dr[None, :, None] * R) * (2 * np.pi / n_fine)
            # J = n × H, M = −n × E
            Jx, Jy, Jz = ny * Hzc - nz_ * Hy, nz_ * Hx - nx * Hzc, nx * Hy - ny * Hx
            Mx, My, Mz = -(ny * Ezc - nz_ * Ey), -(nz_ * Ex - nx * Ezc), -(nx * Ey - ny * Ex)
            # phase e^{jk r̂·r'} for every direction: sum over the surface points
            pts = np.stack([np.broadcast_to(X, Jx.shape).ravel(), np.broadcast_to(Y, Jx.shape).ravel(),
                            np.broadcast_to(Z - z_ref * unit, Jx.shape).ravel()])
            ww = np.broadcast_to(w, Jx.shape).ravel()
            ux = (np.sin(th) * np.cos(ph)).reshape(-1)
            uy = (np.sin(th) * np.sin(ph)).reshape(-1)
            uz = (np.cos(th) * np.ones_like(ph)).reshape(-1)
            cur = np.stack([np.ravel(np.broadcast_to(c, Jx.shape)) * ww for c in (Jx, Jy, Jz, Mx, My, Mz)])  # [6, P]
            res = np.zeros((6, ux.size), complex)
            for s in range(0, ux.size, 64):                     # chunks of directions
                e = slice(s, s + 64)
                phase = np.exp(SGN * 1j * k * (np.outer(ux[e], pts[0]) + np.outer(uy[e], pts[1]) + np.outer(uz[e], pts[2])))
                res[:, e] = cur @ phase.T
            Nx, Ny, Nz = Nx + res[0], Ny + res[1], Nz + res[2]
            Lx, Ly, Lz = Lx + res[3], Ly + res[4], Lz + res[5]
        T = np.radians(theta_deg)[:, None] * np.ones((1, len(phi_deg)))
        P = np.radians(phi_deg)[None, :] * np.ones((len(theta_deg), 1))
        T, P = T.ravel(), P.ravel()
        Nt = Nx * np.cos(T) * np.cos(P) + Ny * np.cos(T) * np.sin(P) - Nz * np.sin(T)
        Np = -Nx * np.sin(P) + Ny * np.cos(P)
        Lt = Lx * np.cos(T) * np.cos(P) + Ly * np.cos(T) * np.sin(P) - Lz * np.sin(T)
        Lp = -Lx * np.sin(P) + Ly * np.cos(P)
        # Balanis 12-10: E_θ = −jk/(4π) (L_φ + η N_θ), E_φ = +jk/(4π) (L_θ − η N_φ) (e^{−jkr}/r dropped)
        Et = (-1j * k / (4 * np.pi)) * (Lp + Z0 * Nt)
        Ep = (1j * k / (4 * np.pi)) * (Lt - Z0 * Np)
        out_t.append(Et.reshape(len(theta_deg), len(phi_deg)))
        out_p.append(Ep.reshape(len(theta_deg), len(phi_deg)))
    return out_t, out_p


def main():
    sim_path = os.path.join(HERE, "sim_data")
    post = "--post" in sys.argv
    m = build()
    if "--xml" in sys.argv:
        m["CSX"].Write2XML(os.path.join(HERE, "geometry.xml"))
        print(m["info"])
        return
    print("mesh", m["info"], flush=True)
    t0 = time.time()
    if not post:
        kw = {"numThreads": int(C["threads"])} if int(C.get("threads") or 0) > 0 else {}
        m["FDTD"].Run(sim_path, cleanup=True, **kw)
    t_fdtd = time.time() - t0
    port, unit = m["port"], m["unit"]
    f_lo, f_hi, f0 = C["f_lo"] * 1e9, C["f_hi"] * 1e9, G["f0_ghz"] * 1e9
    freq = np.linspace(f_lo, f_hi, int(C["n_freq"]))
    port.CalcPort(sim_path, freq)
    s11 = port.uf_ref / port.uf_inc
    zin = port.uf_tot / port.if_tot
    pacc = 0.5 * np.real(port.uf_tot * np.conj(port.if_tot))
    theta = np.arange(0.0, 180.0 + C["theta_step"] / 2, C["theta_step"])
    phis = np.array(C["phi_cuts"], float)
    Ets, Eps = far_field(sim_path, m["info"], unit, m["ffreqs"], theta, phis, m["Z_AP"])
    ff = []
    for i, f in enumerate(m["ffreqs"]):
        Et, Ep = Ets[i], Eps[i]
        ff.append(dict(f_ghz=f / 1e9, theta=_l(theta), phis=_l(phis), Et_re=_l(Et.real), Et_im=_l(Et.imag),
                       Ep_re=_l(Ep.real), Ep_im=_l(Ep.imag), Prad=float("nan"), Dmax_nf2ff_dbi=float("nan"),
                       Pacc=float(np.interp(f, freq, pacc))))
    i0 = int(np.argmin([abs(x["f_ghz"] - G["f0_ghz"]) for x in ff]))
    out = dict(format="feedlab-openems-results", version=2,
               meta=dict(kind=G["kind"], f0_ghz=G["f0_ghz"], params=G["params"], label=C.get("label", "")),
               geometry=G, config=C, mesh=m["info"],
               timing=dict(fdtd_s=t_fdtd, total_s=time.time() - T_START, post_only=post),
               freq_ghz=_l(freq / 1e9), s11_re=_l(s11.real), s11_im=_l(s11.imag),
               zin_re=_l(np.real(zin)), zin_im=_l(np.imag(zin)), pacc=_l(pacc), ff=ff, sphere=None,
               phase_ref="aperture plane z = Z_AP; cylindrical mesh, far field from the dumped NF2FF surface",
               theta=ff[i0]["theta"], phis=ff[i0]["phis"], Et_re=ff[i0]["Et_re"], Et_im=ff[i0]["Et_im"],
               Ep_re=ff[i0]["Ep_re"], Ep_im=ff[i0]["Ep_im"], Dmax_dbi=float("nan"), Prad=float("nan"),
               cells_per_lambda=C["cells_per_lambda"])
    with open(os.path.join(HERE, "results.json"), "w") as fh:
        json.dump(out, fh)
    s11_f0 = 20 * np.log10(abs(np.interp(f0, freq, s11.real) + 1j * np.interp(f0, freq, s11.imag)) + 1e-15)
    print("S11 @ f0 = %.1f dB, %.0f s" % (s11_f0, time.time() - T_START), flush=True)


if __name__ == "__main__":
    main()
