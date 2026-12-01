"""«Buy me a coffee» buttons in the release notes (tools/release_notes_donate.py)."""
import importlib.util
from pathlib import Path
from urllib.parse import parse_qs, urlparse

_spec = importlib.util.spec_from_file_location(
    "release_notes_donate", Path(__file__).resolve().parent.parent / "tools" / "release_notes_donate.py")
rn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rn)


def test_without_account_notes_unchanged():
    assert rn.with_donate("# Note\n\ntesto\n", "") == "# Note\n\ntesto\n"


def test_buttons_and_no_amount_shown():
    out = rn.with_donate("# Note", "sponsor@example.com")
    for it, en, _c, a in rn.TIERS:
        assert f"[![Sponsor {it} · {en}]" in out
    urls = [p.split(")")[0] for p in out.split("](https://www.paypal.com")[1:]]
    assert len(urls) == len(rn.TIERS) == 6
    assert [a for *_x, a in rn.TIERS] == [5, 10, 20, 50, 100, None]
    q = parse_qs(urlparse(rn.donate_url(20, "sponsor@example.com")).query)
    assert q == {"business": ["sponsor@example.com"], "amount": ["20"], "currency_code": ["EUR"], "item_name": ["FeedLab"]}
    assert "amount" not in rn.donate_url(None, "sponsor@example.com")
    visible = "".join(part.split(")", 1)[-1] for part in out.split("]("))
    assert "€" not in out and "EUR" not in visible


def test_rerun_replaces_section():
    once = rn.with_donate("# Note", "a@example.com")
    twice = rn.with_donate(once, "b@example.com")
    assert twice.count(rn.MARK) == 1 and "a%40example.com" not in twice
