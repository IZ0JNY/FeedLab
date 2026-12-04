"""«Sostieni FeedLab»: PayPal donation box and buttons (free amount + sponsor tiers named after feed metals).

Used by the Credits window and by tools/release_notes_donate.py (which loads this file directly, so it must
import only the standard library). The PayPal account is never written in the repository: it comes from
the FEEDLAB_PAYPAL environment variable or from feedlab/paypal.txt, written by the release build from the
PAYPAL_ACCOUNT repository variable. No account = no buttons.
"""
from __future__ import annotations

import html
import os
from pathlib import Path
from urllib.parse import urlencode

# (Italian label, English label, colour, amount in EUR — shown on the buttons since 1.1.0; None = free amount)
TIERS = [("Alluminio", "Aluminium", "#8a949c", 5),
         ("Ottone", "Brass", "#b5952f", 10),
         ("Rame", "Copper", "#b87333", 20),
         ("Argento", "Silver", "#7d8a99", 50),
         ("Oro", "Gold", "#c9a227", 100),
         ("Platino", "Platinum", "#5f6b78", None)]      # for whoever wants to give more
TEXT_IT = ("FeedLab è il frutto di centinaia di ore di progettazione e sviluppo. Se lo usi e lo apprezzi, "
           "considera una piccola donazione per il suo continuo sviluppo. FeedLab te ne sarà grato!")
TEXT_EN = ("FeedLab is the result of hundreds of hours of design and development. If you use it and find it "
           "useful, please consider a small donation towards its continued development. FeedLab will be grateful!")
# the big button of the Credits box: PayPal page without an amount (Ivan, 1.1.0)
BUTTON_IT = "Dona con PayPal"
BUTTON_EN = "Donate with PayPal"
FREE_LEVEL_IT = "Offerta libera"
FREE_LEVEL_EN = "Any amount"
TITLE_IT = "Sostieni FeedLab"
TITLE_EN = "Support FeedLab"
TIERS_IT = "Scegli il livello, poi premi il pulsante:"
TIERS_EN = "Choose a level, then press the button:"


# list of the sponsors, kept only on GitHub (Ivan, 1.0.1): updated without releasing a new version
SPONSORS_URL = "https://github.com/IZ0JNY/FeedLab/blob/main/SPONSORS.md"


def account() -> str:
    acc = os.environ.get("FEEDLAB_PAYPAL", "").strip()
    if not acc:
        try:
            acc = Path(__file__).with_name("paypal.txt").read_text(encoding="utf-8").strip()
        except OSError:
            acc = ""
    return acc


def url(amount: int | None, acc: str | None = None) -> str:
    acc = account() if acc is None else acc
    if not acc:
        return ""
    q = {"business": acc, "amount": amount, "currency_code": "EUR", "item_name": "FeedLab"}
    return "https://www.paypal.com/donate/?" + urlencode({k: v for k, v in q.items() if v is not None})


def tier_label(it: str, en: str, amount: int | None, lang: str = "it") -> str:
    """«Alluminio 5 €» / «Aluminium €5»; Platinum: free amount (amounts shown since 1.1.0, Ivan)."""
    if lang == "en":
        return f"{en} €{amount}" if amount else f"{en} (any amount)"
    return f"{it} {amount} €" if amount else f"{it} (importo libero)"


def buttons_html(lang: str = "it", acc: str | None = None, free: bool = True) -> str:
    """One row of small buttons with their amounts; '' without a PayPal account. free=False leaves out the
    free-amount tier (Platinum), already covered by the big button of the Credits box (Ivan, 1.1.0)."""
    acc = account() if acc is None else acc
    if not acc:
        return ""
    style = ("display:inline-block;margin:0 4px 4px 0;padding:1px 9px;border-radius:4px;color:#fff;"
             "font-size:0.8rem;line-height:1.6;text-decoration:none;white-space:nowrap;background:")
    return "".join(f'<a href="{html.escape(url(a, acc))}" target="_blank" rel="noopener" style="{style}{c}">'
                   f'☕ {html.escape(tier_label(it, en, a, lang))}</a>' for it, en, c, a in TIERS if free or a)


def levels(lang: str = "it") -> list[tuple[str, int | None]]:
    """Choices of the Credits box: free amount first (default), then the tiers with an amount (Ivan, 1.1.0:
    Platinum = free amount, so it is not repeated)."""
    first = FREE_LEVEL_EN if lang == "en" else FREE_LEVEL_IT
    return [(first, None)] + [(tier_label(it, en, a, lang), a) for it, en, _c, a in TIERS if a]


def button_label(level: str, lang: str = "it") -> str:
    """«💳 Dona con PayPal (Oro 100 €)» — the big button shows the chosen level."""
    if level in (FREE_LEVEL_IT, FREE_LEVEL_EN):
        level = level.lower()                     # «Dona con PayPal (offerta libera)»
    return f"💳 {BUTTON_EN if lang == 'en' else BUTTON_IT} ({level})"


BOX_CSS = """<style>
.st-key-{key} {{max-width:720px;border:2px solid #0070ba;border-radius:10px;background:#eef6fc;padding:10px 16px 6px 16px;}}
.st-key-{key} p {{color:#1c2b36;}}
.st-key-{key} a[data-testid="stBaseLinkButton-primary"] {{background:#0070ba;border-color:#0070ba;color:#fff;
  border-radius:22px;padding:6px 22px;font-weight:700;box-shadow:0 2px 5px rgba(0,0,0,.25);}}
.st-key-{key} a[data-testid="stBaseLinkButton-primary"] p {{color:#fff;font-size:1.05rem;font-weight:700;}}
</style>"""
