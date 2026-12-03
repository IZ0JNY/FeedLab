"""3D detail of the plate – feed coupling: stack, threads by role, hole check, figure."""
import numpy as np
import pytest

from feedlab import assembly3d as A, geometry, mounting, plate

CASES = [("w2imu", 24.048, "WR-42", s) for s in ("feed_side", "guide_side", "plate_screwed")] + \
        [("pickett_potter", 47.088, "WR-22", s) for s in ("round_feed_side", "round_guide_side")]


@pytest.fixture(autouse=True)
def _no_mount():
    yield
    geometry.MOUNT.clear()
    geometry.MOUNT.update(wg=None, system="metric", pol="V", plate_screw=None, plate_t=None)


def _build(kind, f, wg, scheme, pol="V"):
    d = mounting.defaults(scheme, wg, f, "metric")
    geometry.MOUNT.clear()
    g0 = geometry.build(kind, f, fD=0.7)
    plv = plate.design_plate(f, wg, 2 * g0.r_input, pol, None, True, holes="metric", plate_screw=d["plate_screw"],
                             base_holes=d["base_holes"], thread=d["thread"], cbore=d["cbore"], pins=d["pins"],
                             plate_tap=d["plate_tap"], plate_head=d["plate_head"])
    geometry.MOUNT.update({"wg": wg, "system": "metric", "pol": pol, "plate_screw": d["plate_screw"],
                           "plate_t": plv.body_t, "base_holes": d["base_holes"], "thread": d["thread"],
                           "cbore": d["cbore"], "pins": d["pins"], "plate_head": d["plate_head"],
                           "plate_tap": d["plate_tap"]})
    return plv, geometry.build(kind, f, fD=0.7)


@pytest.mark.parametrize("kind,f,wg,scheme", CASES)
def test_holes_line_up_and_threads_by_role(kind, f, wg, scheme):
    plv, g = _build(kind, f, wg, scheme)
    rows, worst, problems = A.hole_check(plv, g)
    assert rows and not problems and worst < 1e-6
    assert all(r["Esito"].startswith("✓") for r in rows)
    st = A.stack(plv, g)
    assert st["threads"] and st["screws"]
    parts = {t.part for t in st["threads"] if t.role == "flange"}
    expected = {"feed_side": "guide", "round_feed_side": "guide", "guide_side": "feed", "round_guide_side": "feed",
                "plate_screwed": "plate"}[scheme]
    assert parts == {expected}                       # where the waveguide screws are threaded
    if scheme == "plate_screwed":                    # plate → feed screws: blind threads in the feed, other colour
        pt = [t for t in st["threads"] if t.role == "plate"]
        assert len(pt) == 4 and all(t.part == "feed" for t in pt)
        c = A.cut_angles(plv)
        assert c[A.CUT_AWAY] != c[A.CUT_FLANGE] != c[A.CUT_OTHER]
    for sc in st["screws"]:                          # waveguide screws cross the plate, plate screws reach the feed
        lo, hi = sorted((sc.z_bear, sc.z_tip))
        z = -st["T"] if sc.role == "flange" else 0.0
        assert lo < z + 1e-6 and hi > z


def test_misaligned_hole_is_reported():
    plv, g = _build("w2imu", 24.048, "WR-42", "guide_side")
    g.mount.feed_holes[0].x += 0.3
    rows, worst, problems = A.hole_check(plv, g)
    assert worst == pytest.approx(0.3, abs=1e-6) and problems
    assert sum(not r["Esito"].startswith("✓") for r in rows) == 1


def test_small_through_hole_is_reported():
    plv, g = _build("w2imu", 24.048, "WR-42", "guide_side")
    for h in plv.mount.plate_holes:
        h.dia = 2.5                                  # M3 screws cannot pass
    _, _, problems = A.hole_check(plv, g)
    assert problems and "troppo piccolo" in problems[0]


@pytest.mark.parametrize("pol", ["V", "H"])
def test_figure_every_cut(pol):
    plv, g = _build("w2imu", 24.048, "WR-42", "plate_screwed", pol)
    names = set()
    for cut in list(A.cut_angles(plv).values()) + [None]:
        fig = A.assembly_fig(plv, g, cut=cut, explode=5.0)
        names |= {d.name for d in fig.data}
    assert {"Base del feed", "Piastrina λ/4", "Flangia della guida", "Filetti feed → guida esterna",
            "Filetti piastrina → feed", "Viti piastrina → feed", "Assi dei fori"} <= names
    fig = A.assembly_fig(plv, g, cut=None, screws=False, guide=False)
    assert "Flangia della guida" not in {d.name for d in fig.data}


def test_plate_counterbores_face_the_waveguide():
    """The plate → feed screws enter from the waveguide side: their counterbores are on the plate face at z = −T."""
    import numpy as np
    plv, g = _build("w2imu", 24.048, "WR-42", "plate_screwed")
    T = A.stack(plv, g)["T"]
    v, _ = A.parts_mesh(plv, g)["plate"]
    for h in (h for h in plv.mount.plate_holes if h.kind == "cbore"):
        r = np.hypot(v[:, 0] - h.x, v[:, 1] - h.y)
        z = v[np.abs(r - h.cb_dia / 2) < 0.02, 2]
        assert len(z) and z.min() > -T - 1e-6 and z.max() < -T + h.cb_depth + 1e-6


@pytest.mark.parametrize("scheme", ["round_feed_side", "round_guide_side"])
def test_dowels_sit_in_holes_from_the_plate_side(scheme):
    """Waveguide dowels: thinner than their holes, and the flange hole is drilled from the face against the
    plate, so the pin never crosses solid metal (coincident section faces flicker when the view rotates)."""
    import numpy as np
    plv, g = _build("pickett_potter", 47.088, "WR-22", scheme)
    st = A.stack(plv, g)
    T, G = st["T"], st["guide"]["G"]
    v, _ = A.parts_mesh(plv, g)["guide"]
    for x, y, d, z0, z1 in st["pins"]:
        assert z0 > -T - G and z1 > 0
        r = np.hypot(v[:, 0] - x, v[:, 1] - y)
        z = v[np.abs(r - d / 2) < 0.02, 2]                # wall of the dowel hole in the flange
        assert len(z) and z.max() > -T - 1e-6 and z.min() < z0
    fig = A.assembly_fig(plv, g)
    assert any(t.name == "Pin" and t.color == A.COL["pin"] for t in fig.data)


def test_transparent_parts_show_the_screws():
    """«Pezzi trasparenti»: flange, plate and feed base see-through, screws and pins stay solid."""
    plv, g = _build("w2imu", 24.048, "WR-42", "plate_screwed")
    parts = {"Base del feed", "Piastrina λ/4", "Flangia della guida"}
    fig = A.assembly_fig(plv, g, transparent=True)
    for d in fig.data:
        if d.type == "mesh3d":
            assert (d.opacity == A.PART_OPACITY) if d.name in parts else d.opacity in (None, 1.0)
    fig = A.assembly_fig(plv, g)
    assert all(d.opacity in (None, 1.0) for d in fig.data if d.type == "mesh3d")


def test_whole_view_whole_feed_beside_the_cut():
    """Whole view beside the cut-away: the whole horn on the plate, not cut, light (no thread surfaces nor axes),
    same view direction and frame height as the cut-away."""
    plv, g = _build("w2imu", 24.048, "WR-42", "plate_screwed")
    cut = list(A.cut_angles(plv).values())[0]
    a, b = A.assembly_pair(plv, g, cut=cut, transparent=True, frame_w=520)
    names = {d.name for d in b.data}
    assert "Feed" in names and "Assi dei fori" not in names and not any("Filetti" in n for n in names)
    feed = next(d for d in b.data if d.name == "Feed")
    assert max(feed.z) > A.stack(plv, g)["tb"] + 20          # the whole horn, well above the base
    assert b.layout.showlegend is False and a.layout.height == b.layout.height
    da, db = a.layout.scene.camera, b.layout.scene.camera
    va = np.array([da.eye.x - da.center.x, da.eye.y - da.center.y, da.eye.z - da.center.z])
    vb = np.array([db.eye.x - db.center.x, db.eye.y - db.center.y, db.eye.z - db.center.z])
    assert np.allclose(va / np.linalg.norm(va), vb / np.linalg.norm(vb), atol=1e-6)
