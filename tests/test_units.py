"""Lengths in mm and inch everywhere (Ivan, 2026-12-03): chosen unit first, the other one in brackets."""
import pytest

from feedlab import i18n, units


@pytest.mark.parametrize("system,src,out", [
    ("metric", "λ = 12.474 mm", "λ = 12.474 mm (0.4911 in)"),
    ("imperial", "λ = 12.474 mm", "λ = 0.4911 in (12.474 mm)"),
    ("metric", "Base quadrata 41.40 × 41.40 mm come", "Base quadrata 41.40 × 41.40 mm (1.630 × 1.630 in) come"),
    ("imperial", "fori Ø3.4 mm", "fori Ø0.134 in (Ø3.4 mm)"),
    ("metric", "da 3.2 a 3.6 mm", "da 3.2 a 3.6 mm (0.126 a 0.142 in)"),
    ("imperial", "±0.05 mm", "±0.002 in (±0.05 mm)"),
    ("metric", "centro di fase +1.20 mm", "centro di fase +1.20 mm (+0.047 in)"),
])
def test_dual(system, src, out):
    assert units.dual(src, system) == out


@pytest.mark.parametrize("src", ["Spessore (mm)", "M3×12", "10 mm/s", "2 mm²", "47.088 GHz (6mm)",
                                 'Ø0.134" (3.40 mm) · foro', 'Ø3.40 mm (0.134") · foro', '4-40 UNC × 1/2" (12.7 mm)'])
def test_left_alone(src):
    for system in units.SYSTEMS:
        assert units.dual(src, system) == src


def test_idempotent():
    for system in units.SYSTEMS:
        for s in ("λ = 12.474 mm", "41.40 × 41.40 mm", "Ø3.4 mm e ±0.05 mm", "da 3.2 a 3.6 mm"):
            once = units.dual(s, system)
            assert units.dual(once, system) == once


def test_drawing_dims():
    assert units.dims_text("L = 152.80", "metric") == "L = 152.80 [6.016]"
    assert units.dims_text("Ø21.976 = A_input", "imperial", stacked=True) == "Ø0.8652 = A_input\n[21.976]"
    assert units.dims_text("α = 27.11°", "metric") == "α = 27.11°"
    assert units.callout_text("Ø3.4 passante, lamatura Ø6.5 prof. 3.4", "metric") == \
        "Ø3.4 [0.134] passante, lamatura Ø6.5 [0.256] prof. 3.4 [0.134]"
    assert units.drawing_units_note("imperial") == "inch [mm]"


class _Box:
    def __init__(self):
        self.calls = []

    def number_input(self, label, *a, **kw):
        self.calls.append(("number_input", label))
        return 2.0

    def caption(self, txt, **kw):
        self.calls.append(("caption", txt))

    def metric(self, label, value, delta=None, **kw):
        self.calls.append(("metric", label, value))

    def dataframe(self, data, **kw):
        self.calls.append(("dataframe", data))


def test_proxy_inputs_metrics_tables():
    old = units.get_system()
    try:
        units.set_system("imperial")
        box = _Box()
        st = i18n.wrap(box)
        st.number_input("Spessore parete (mm)", 0.2, 10.0)
        assert box.calls[-1] == ("caption", "= 0.0787 in")
        st.metric("λ", "28.915 mm")
        assert box.calls[-1] == ("metric", "λ · 28.915 mm", "1.1384 in")
        st.dataframe([{"Ø (mm)": 3.4, "Nome": "foro Ø3.4 mm"}])
        row = box.calls[-1][1][0]
        assert list(row) == ["Ø (in)", "Ø (mm)", "Nome"] and row["Nome"] == "foro Ø0.134 in (Ø3.4 mm)"
    finally:
        units.set_system(old)
