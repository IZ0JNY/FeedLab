# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Camera fit for the plotly 3D views: the part fills 90 % of the frame and stays whole (Ivan, 2026-12-02).

Orthographic camera (Ivan, 2026-12-02: with the perspective camera close up, round plates looked bent). In
orthographic projection plotly's size on screen does not depend on the camera distance nor on the frame width:
an axis with aspectratio 1 spans K_ORTHO of the frame height (measured). The part keeps its true proportions and
is scaled through aspectratio until the larger of its two projected extents is `fill` of the frame (width counted
with the frame aspect `ratio` = width / height); the camera looks at the middle of the part.
"""
from __future__ import annotations

import numpy as np

K_ORTHO = 0.463


def _pts(fig):
    xs, ys, zs = [], [], []
    for tr in fig.data:
        x, y, z = getattr(tr, "x", None), getattr(tr, "y", None), getattr(tr, "z", None)
        if x is None or y is None or z is None:
            continue
        a = np.array([x, y, z], dtype=float).T
        a = a[np.isfinite(a).all(axis=1)]
        if len(a):
            xs.append(a)
    return np.vstack(xs) if xs else np.zeros((1, 3))


def _norm(fig):
    v = _pts(fig)
    lo, hi = v.min(0), v.max(0)
    rng = hi - lo
    asp = np.maximum(rng / max(rng.max(), 1e-9), 0.02)
    return (v - lo) / np.where(rng > 0, rng, 1.0) * asp - asp / 2


def _basis(direction):
    d0 = np.asarray(direction, float)
    d0 = d0 / np.linalg.norm(d0)
    r = np.cross(-d0, np.array([0.0, 0.0, 1.0]))
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0.0, 0.0])
    r /= np.linalg.norm(r)
    return d0, r, np.cross(r, -d0)


def shape_ratio(fig, direction) -> float:
    """Vertical / horizontal extent of the part as seen from `direction` (orthographic): sizes the frame."""
    c = _norm(fig)
    _, r, u = _basis(direction)
    return float(np.ptp(c @ u) / max(np.ptp(c @ r), 1e-9))


def fit(fig, direction, ratio: float, fill: float = 0.90):
    """Set aspectratio (true proportions) and the camera eye of `fig` (plotly figure with one 3D scene)."""
    c = _norm(fig)
    asp = np.maximum(np.ptp(c, axis=0), 0.02)
    d0, r, u = _basis(direction)
    pu, pr = c @ u, c @ r
    k = fill / (K_ORTHO * max(np.ptp(pu), np.ptp(pr) / ratio, 1e-9))
    sh = k * ((pu.max() + pu.min()) / 2 * u + (pr.max() + pr.min()) / 2 * r)
    e = sh + d0 * 4.0 * k                   # far enough not to clip the part (the distance does not change the size)
    a = asp * k
    fig.update_layout(scene_aspectmode="manual", scene_aspectratio=dict(x=a[0], y=a[1], z=a[2]),
                      scene_camera=dict(eye=dict(x=e[0], y=e[1], z=e[2]), center=dict(x=sh[0], y=sh[1], z=sh[2]),
                                        projection=dict(type="orthographic")))
    return fig


# ------------------------------------------------------------------ metal surface style (Ivan, 2026-12-04)
# Flat shading on the coarse mesh drew every facet of the horn as a vertical stripe. The solids are tessellated
# finer (FINE_ANGLE) and shaded smoothly: OpenCascade gives each face of the solid its own vertices, so the
# normals are averaged inside a face (round surfaces look round) and stay sharp at the edges between faces.
# plotly's light: with the orthographic camera only a light with z <= 0 in plotly's own frame lights the faces
# turned towards the viewer (any z > 0 left the whole part one dark grey, measured); this position lights the
# front faces from the upper left, as in a CAD program, and stays fixed to the part when the view is rotated.
FINE_ANGLE = 0.05          # rad: curved faces in ≈ 3° segments
LIGHT = dict(ambient=0.45, diffuse=0.75, specular=0.35, roughness=0.35, fresnel=0.15,
             facenormalsepsilon=0, vertexnormalsepsilon=0)
LIGHT_POS = dict(x=6e4, y=-1e5, z=-5e4)
EDGE_DEG = 28.0            # an edge between two faces bent more than this is drawn as a thin dark line


def surface(**kw) -> dict:
    """Mesh3d keyword arguments of the smooth metal look (extra keywords win)."""
    return {"flatshading": False, "lighting": LIGHT, "lightposition": LIGHT_POS, **kw}


def feature_edges(v, f, deg: float = EDGE_DEG) -> np.ndarray:
    """Sharp edges of a triangle mesh as polyline rows (x, y, z) with NaN rows between segments: the outline of
    the faces (base, holes, steps) that makes a grey part readable. Vertices are welded by position first, so
    the edges between two faces of the solid are found even if each face has its own vertices; the seam of a
    cylinder (two faces meeting flat) is not an edge."""
    v = np.asarray(v, float)
    f = np.asarray(f, int)
    if not len(f):
        return np.zeros((0, 3))
    scale = max(float(np.ptp(v, axis=0).max()), 1e-9)
    key = np.round(v / (scale * 1e-6)).astype(np.int64)
    _, weld = np.unique(key, axis=0, return_inverse=True)
    weld = weld.ravel()
    fw = weld[f]
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ok = np.linalg.norm(n, axis=1) > 1e-12 * scale * scale
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    e = np.concatenate([fw[:, [0, 1]], fw[:, [1, 2]], fw[:, [2, 0]]])
    fid = np.tile(np.arange(len(f)), 3)
    keep = ok[fid] & (e[:, 0] != e[:, 1])
    e, fid = np.sort(e[keep], axis=1), fid[keep]
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    same = np.all(e[1:] == e[:-1], axis=1)
    cos_t = np.cos(np.radians(deg))
    sharp = []
    i = 0
    while i < len(e):
        j = i + 1
        while j < len(e) and same[j - 1]:
            j += 1
        fs = fid[i:j]
        if j - i == 1 or np.min(n[fs] @ n[fs[0]]) < cos_t:     # open border, or a bend between two faces
            sharp.append(e[i])
        i = j
    if not sharp:
        return np.zeros((0, 3))
    pos = np.zeros((weld.max() + 1, 3))
    pos[weld] = v
    s = np.asarray(sharp)
    out = np.full((len(s) * 3, 3), np.nan)
    out[0::3], out[1::3] = pos[s[:, 0]], pos[s[:, 1]]
    return out


def edge_trace(v, f, color: str = "#3d4247", width: float = 1.5, deg: float = EDGE_DEG):
    """Scatter3d of the sharp edges (no hover, no legend), or None for a mesh without any."""
    import plotly.graph_objects as go
    e = feature_edges(v, f, deg)
    if not len(e):
        return None
    return go.Scatter3d(x=e[:, 0], y=e[:, 1], z=e[:, 2], mode="lines", hoverinfo="skip", showlegend=False, name="",
                        line=dict(color=color, width=width))
