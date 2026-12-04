"""«Buy me a coffee»: PayPal sponsor buttons in Credits and in the release notes."""
import importlib.util
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from feedlab import donate, i18n

_spec = importlib.util.spec_from_file_location(
    "release_notes_donate", Path(__file__).resolve().parent.parent / "tools" / "release_notes_donate.py")
rn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rn)
ACC = "sponsor@example.com"


def test_tiers():
    assert [(it, en, a) for it, en, _c, a in donate.TIERS] == [
        ("Alluminio", "Aluminium", 5), ("Ottone", "Brass", 10), ("Rame", "Copper", 20),
        ("Argento", "Silver", 50), ("Oro", "Gold", 100), ("Platino", "Platinum", None)]
    q = parse_qs(urlparse(donate.url(20, ACC)).query)
    assert q == {"business": [ACC], "amount": ["20"], "currency_code": ["EUR"], "item_name": ["FeedLab"]}
    assert "amount" not in donate.url(None, ACC)


def test_no_account_nothing_shown(monkeypatch):
    monkeypatch.delenv("FEEDLAB_PAYPAL", raising=False)
    monkeypatch.setattr(donate, "account", lambda: "")
    assert donate.url(5) == "" and donate.buttons_html() == ""
    assert rn.with_donate("# Note\n", "") == "# Note\n"


def test_credits_buttons_amounts_hidden():
    for lang in ("it", "en"):
        h = donate.buttons_html(lang, ACC)
        assert h.count("<a ") == 6 and "€" not in h and ">☕ " in h
    assert "Platinum" in donate.buttons_html("en", ACC) and "Platino" in donate.buttons_html("it", ACC)
    assert i18n.tr(donate.TEXT_IT, "en") == donate.TEXT_EN


def test_release_notes():
    out = rn.with_donate("# Note", ACC)
    for it, en, _c, _a in donate.TIERS:
        assert f"[![Sponsor {it} · {en}]" in out
    assert out.count("](https://www.paypal.com") == 6 and "€" not in out
    twice = rn.with_donate(rn.with_donate(out, "a@example.com"), "b@example.com")
    assert twice.count(rn.MARK) == 1 and "a%40example.com" not in twice


def test_section_after_newest_version():
    notes = "## FeedLab 2\n\nnew\n\n---\n\n## FeedLab 1\n\nold\n"
    out = rn.with_donate(notes, ACC)
    assert out.index(rn.MARK) < out.index("## FeedLab 1") and out.index("new") < out.index(rn.MARK)
    again = rn.with_donate(out, "b@example.com")
    assert again.count(rn.MARK) == 1 and again.count("## FeedLab 1") == 1 and "old" in again
    assert rn.with_donate(out, "").count(rn.MARK) == 0



def test_sponsors_only_on_github():
    from feedlab import credits
    assert not hasattr(credits, "SPONSORS")
    assert (Path(__file__).resolve().parent.parent / "SPONSORS.md").exists()
    assert donate.SPONSORS_URL.endswith("/SPONSORS.md")
    assert i18n.tr("Elenco degli sponsor su GitHub", "en") == "List of sponsors on GitHub"


def test_credits_box_free_amount():
    for lang, txt, btn in (("it", donate.TEXT_IT, donate.FREE_IT), ("en", donate.TEXT_EN, donate.FREE_EN)):
        h = donate.box_html(lang, ACC)
        assert btn in h and donate.SPONSORS_URL in h and "€" not in h
        assert h.count("https://www.paypal.com/donate/") == 7      # free amount + 6 tiers
    assert "amount=" not in donate.box_html("it", ACC).split('href="')[1].split('"')[0]
    for it, en in ((donate.FREE_IT, donate.FREE_EN), (donate.TITLE_IT, donate.TITLE_EN),
                   (donate.TIERS_IT, donate.TIERS_EN), (donate.SPONSORS_IT, donate.SPONSORS_EN)):
        assert i18n.tr(it, "en") == en
    assert donate.box_html("it", "") == ""
