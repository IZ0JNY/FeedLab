"""Every editable dimension of the axisymmetric feeds has its place on the axial section (hover highlight)."""
import pytest

from feedlab import geometry, section_marks

KINDS = ["open_circular", "w2imu", "w2imu_oe2igl", "large_w2imu", "skobelev", "pickett_potter", "conical",
         "ve4ma", "chaparral", "axial_corrugated", "iz0jny"]
SKIP = {"rings", "flange_diam", "flange_thickness", "outer_fillet_R", "las", "outer_diam", "length",
        "opening_deg", "eta_guide_pct", "z_head", "delta"}


@pytest.mark.parametrize("kind", KINDS)
def test_marks_cover_the_dimensions(kind):
    g = geometry.build(kind, 10.368, fD=0.7)
    m = section_marks.marks(g)
    want = [k for k, v in g.params.items() if isinstance(v, (int, float)) and k not in SKIP]
    if kind != "axial_corrugated":
        want += ["length"] if "length" in g.params and kind in ("open_circular", "ve4ma", "chaparral") else []
    assert [k for k in want if k not in m] == []
    for segs in m.values():
        for seg in segs:
            assert len(seg) == 4 and all(abs(x) < 1e4 for x in seg)
