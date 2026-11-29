"""docs/VALIDATION.md is the output of tools/build_validation.py with the current fast simulator."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_validation_page_is_up_to_date():
    spec = importlib.util.spec_from_file_location("build_validation", ROOT / "tools" / "build_validation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    text = mod.build()
    assert "| W2IMU Dual-Mode Feedhorn, OE2IGL |" in text and "## Misure" in text
    old = (ROOT / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    num = re.compile(r"[-+]?\d+\.\d+")
    assert num.sub("#", old) == num.sub("#", text), "docs/VALIDATION.md is stale: run python tools/build_validation.py"
    a, b = [float(x) for x in num.findall(old)], [float(x) for x in num.findall(text)]
    assert all(abs(x - y) <= 0.15 for x, y in zip(a, b)), "numbers changed: run python tools/build_validation.py"
