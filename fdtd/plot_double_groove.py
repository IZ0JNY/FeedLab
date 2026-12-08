# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""η and spillover vs f/D from openEMS far fields: python fdtd/plot_double_groove.py out.png "name=results.json" ..."""
import sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from feedlab import deep_analysis, efficiency
from feedlab.waveguide import wavelength_mm
def curve(path, fds):
    r = deep_analysis.load(path); out=[]
    for fd in fds:
        pc = deep_analysis.phase_center(r.ff_at(r.f0).pattern(), fd, wavelength_mm(r.f0))
        es=[efficiency.dish_efficiency(ff.pattern().shifted(pc["d_mm"]/wavelength_mm(ff.f_ghz)), fd, 0.0) for ff in r.ff]
        out.append((np.mean([e.total for e in es]), np.mean([e.spillover for e in es])))
    return np.array(out)
if __name__ != "__main__": pass
fds = np.arange(0.40, 1.21, 0.01)
cases = [(a.split("=")[0], a.split("=")[1]) for a in sys.argv[2:]]
fig, ax = plt.subplots(figsize=(10, 6), dpi=150)
cols = ["#c0392b", "#7f8c8d", "#2c6fbb", "#27ae60"]
for (name, p), c in zip(cases, cols):
    cv = curve(p, fds)
    ax.plot(fds, 100*cv[:,0], color=c, lw=2.2, label=f"{name}: η")
    ax.plot(fds, 100*cv[:,1], color=c, lw=1, ls="--", label=f"{name}: spillover")
    i = np.argmax(cv[:,0]); ax.annotate(f"{100*cv[i,0]:.1f} % @ {fds[i]:.2f}", (fds[i], 100*cv[i,0]), xytext=(0,8), textcoords="offset points", ha="center", color=c, fontsize=9)
for x, lab in ((0.6905, "243 vera\n(eq 0.69, offset 0.6)"), (0.75, "progetto\n(eq 0.75, offset ≈ 0.66)")):
    ax.axvline(x, color="k", lw=0.7, ls=":"); ax.text(x+0.005, 52 if x < 0.72 else 56, lab, fontsize=8)
ax.set_xlabel("f/D (fuoco primario o equivalente offset)"); ax.set_ylabel("%")
ax.set_ylim(50, 96); ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="lower right")
ax.set_title("Feed Double Groove IZ0JNY vs Skobelev e corrugato 243 (openEMS λ/80, 24.048 GHz): η feed e spillover vs f/D, media ±2 %", fontsize=10)
fig.tight_layout(); fig.savefig(sys.argv[1]); print(sys.argv[1])
