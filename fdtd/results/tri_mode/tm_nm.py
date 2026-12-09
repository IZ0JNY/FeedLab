import sys, numpy as np; sys.argv=["x","0"]
exec(open("/tmp/tm_mm.py").read().split("sk = op.FAMILIES")[0])
def c(x):
    try: return -score(tm.build(x, F, FD))
    except Exception: return 1.0
best=None
for x0 in ([1.0925,1.3491,0.0,1.36,0.0,2.9172,1.8274],[1.0925,1.3491,1.0,1.75,0.3,2.0,2.0],[1.0924,1.515,0.9072,1.6428,0.6055,2.3261,1.9258]):
    r=optimize.minimize(c,x0,method="Nelder-Mead",options={"maxfev":400,"xatol":1e-3,"fatol":1e-5})
    print("NM", -r.fun, np.round(r.x,4).tolist(), flush=True); score(tm.build(r.x,F,FD),True)
