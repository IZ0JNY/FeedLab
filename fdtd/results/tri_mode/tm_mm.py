import sys, json, time, numpy as np; sys.path.insert(0, "/home/claude/feedlab/fdtd"); sys.path.insert(0, "/home/claude/feedlab")
from feedlab import modematch, efficiency
from feedlab.waveguide import wavelength_mm
import tri_mode as tm, optimize as op
from scipy import optimize
F, FD, TSKY, TRX = 24.048, 0.6905, 36.85, 82.0
lam = wavelength_mm(F)
def tsys(sp): return sp*TSKY + (1-sp)*(0.25*290+0.75*TSKY) + TRX
TREF = tsys(0.92)
def score(geo, verbose=False):
    r = modematch.simulate(geo.staircase(lam/20), [F], n_modes=14)
    pat = modematch.aperture_pattern(r, 0, F, n_rho=24, n_phi=24, n_theta=181)
    d, _ = efficiency.phase_center_by_efficiency(pat, FD, span_lambda=2.0, step=0.05)
    e = efficiency.dish_efficiency(pat.shifted(d), FD, 0.0)
    g = 10 ** (float(r.s11_db[0]) / 20)
    gt = e.total * (1 - g*g) * TREF / tsys(e.spillover)
    if verbose: print(f"  mm: G/T {gt:.4f} eta {e.total:.4f} spill {e.spillover:.3f} S11 {float(r.s11_db[0]):.1f}", flush=True)
    return gt
sk = op.FAMILIES["skobelev"]
xs = list(json.load(open("results/skobelev_fD0.69_243gt40_best.json"))["x"].values())
print("Skobelev best (FDTD λ/80 G/T 79.65):"); score(sk.build(xs, F, FD), True)
def c(x):
    try: return -score(tm.build(x, F, FD))
    except Exception: return 1.0
t=time.time(); c(tm.SEED); print("one eval s", time.time()-t, flush=True)
r = optimize.differential_evolution(c, tm.BOUNDS, maxiter=int(sys.argv[1]) if len(sys.argv)>1 else 30, popsize=10, seed=1, polish=False, workers=1,
    callback=lambda xk, convergence=None: print("gen best", -c(xk), np.round(xk,3).tolist(), flush=True))
print("BEST", -r.fun, np.round(r.x,4).tolist()); score(tm.build(r.x, F, FD), True)
json.dump(list(map(float, r.x)), open("/tmp/tm_mm_best.json","w"))
def cs(x):
    try: return -score(sk.build(x, F, FD))
    except Exception: return 1.0
rs = optimize.minimize(cs, xs, method="Nelder-Mead", options={"maxfev": 150})
print("Skobelev mm-opt", -rs.fun, np.round(rs.x,4).tolist())
