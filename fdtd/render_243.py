# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""3D views (PNG) of the Axial Corrugated feeds for the Andrew 243 with their λ/4 WR matching plate, from the FeedLab
project files (same solids as FeedLab: cad.mesh for the feed, plate.mesh for the plate). Visual only, not drawings.

    python fdtd/render_243.py          # needs cadquery + pyvista; writes fdtd/results/preview_andrew243/
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

from feedlab import cad, geometry, plate, project

ROOT = Path(__file__).resolve().parent.parent
SRCS = [ROOT / "feeds" / "axial_corrugated_andrew243_fD0.75", ROOT / "feeds" / "axial_corrugated_passo4_andrew243_fD0.78",
        ROOT / "feeds" / "axial_corrugated_cnc_andrew243_fD0.78"]
OUT = Path(__file__).resolve().parent / "results" / "preview_andrew243"
ALU, PLATE = "#b9bec4", "#d9a441"


def poly(v, f):
    return pv.PolyData(np.asarray(v, float), np.hstack([np.full((len(f), 1), 3), np.asarray(f)]).astype(np.int64))


def half_section(geo, n_phi: int = 181):
    """Half of the feed (y < 0) with the cut faces filled: the axial slots, the guide and the step face in section."""
    v, f = cad.profile_mesh(geo, n_phi=n_phi, cut_deg=180.0)
    mesh = poly(v, f)
    for ph in (np.pi, 2 * np.pi):
        for P in geo.polygons:
            pts = np.array([(r * np.cos(ph), r * np.sin(ph), z) for r, z in P])
            mesh = mesh.merge(pv.PolyData(pts, np.hstack([[len(pts)], np.arange(len(pts))])).triangulate())
    return mesh


def render(path: Path) -> Path:
    d = json.loads(path.read_text())
    i = d["inputs"]
    f = i["f_ghz"]
    geo = geometry.build(i["feed_kind"], f, fD=i["fd_design"], **i["overrides"])
    pl = project.plate_obj({"wr_wg": i["wr_wg"], "plate_rf": i["plate_rf"], "mount_ui": i.get("mount_ui")}, f)
    pvv, pvf = plate.mesh(pl)
    pvv = np.asarray(pvv, float) - [0, 0, pl.body_t]            # plate under the feed input (feed z = 0)
    r = d["results"]
    title = (f"Axial Corrugated per Andrew 243, {f:g} GHz (f/D eq. {i['fd_design']:g}, passo {geo.params['pitch']:.2f} mm)\n"
             f"Ø {2 * geo.outer_radius:.1f} mm, L {geo.length:.1f} mm, piastrina {pl.wg} {pl.thickness:.2f} mm\n"
             f"openEMS λ/80: η {r['eta'] * 100:.1f} %, T ant {r['t_ant_K']:.1f} K, S11 {r['s11_db']:.1f} dB")
    feed = poly(*cad.mesh(geo)).clean().triangulate()
    pla = poly(pvv, pvf).clean().triangulate()
    p = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(3000, 1150), border=False)
    views = [("vista dall'apertura", False, (0.9, -1.5, 1.3)),
             ("sezione: slot assiali, guida d'ingresso, piastrina lambda/4", True, (0.35, 1.6, 0.45)),
             ("da sotto: piastrina WR e apertura rettangolare", False, (0.9, -1.4, -1.1))]
    for col, (txt, cut, eye) in enumerate(views):
        p.subplot(0, col)
        a, b = (half_section(geo), pla.clip_closed_surface(normal="y")) if cut else (feed, pla)
        p.add_mesh(a, color=ALU, specular=0.4, ambient=0.3)
        p.add_mesh(b, color=PLATE, specular=0.4, ambient=0.3)
        p.add_text(txt, position="upper_left", font_size=13, color="black")
        p.camera_position = [eye, (0, 0, 0), (0, 0, 1)]
        p.reset_camera()
        p.camera.zoom(1.3)
        p.set_background("white")
    p.subplot(0, 0)
    p.add_text(title.replace("λ", "lambda").replace("η", "eta"), position="lower_left", font_size=17, color="black")
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / path.name.replace("_2.4m.feedlab.json", "_3d_piastrina.png")
    p.screenshot(str(out))
    p.close()
    return out


def main():
    for src in SRCS:
        for path in sorted(src.glob("*.feedlab.json")):
            print(render(path))


if __name__ == "__main__":
    sys.exit(main())
